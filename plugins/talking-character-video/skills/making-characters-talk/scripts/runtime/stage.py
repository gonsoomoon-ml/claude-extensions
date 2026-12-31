"""The renderer, the camera and the lamps."""
import math
import threading

import bpy
from mathutils import Vector

from shapes import color, link

GPUS = ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI")


def graphics_chip():
    """switches the graphics chip on and names it; None when there is only the processor"""
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in GPUS:
        try:
            p.compute_device_type = kind
        except TypeError:           # this Blender was built without it
            continue
        p.get_devices()
        chips = [d for d in p.devices if d.type == kind]
        if chips:
            for d in p.devices:
                d.use = d.type == kind
            return f"{chips[0].name} ({kind})"
    return None


def engine(width, height, samples=32, processor=False, fast=False):
    """Cycles follows the light exactly. fast: EEVEE, with flatter light and coarser fur; it needs the graphics chip. Returns what does the work"""
    s = bpy.context.scene
    chip = None if processor else graphics_chip()
    fast = fast and bool(chip)
    s.render.engine = "BLENDER_EEVEE" if fast else "CYCLES"
    e = s.eevee
    e.taa_render_samples, e.use_shadows, e.shadow_ray_count, e.shadow_step_count, e.use_raytracing = samples, True, 2, 8, False
    s.render.hair_type = "STRIP"                    # hairs as thin as they are, not one pixel wide
    c = s.cycles
    c.device = "GPU" if chip else "CPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, .03
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 6, 3, 2, 3, 12
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
    c.seed, c.use_animated_seed = 7, False          # the same grain in every picture: a moving one would flicker
    r = s.render
    r.use_persistent_data = True                    # keeps what did not change from one picture to the next
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    s.view_settings.view_transform, s.view_settings.look = "Khronos PBR Neutral", "None"        # clothes keep their colors
    return (chip or "the processor") + (", fast" if fast else "")


class Camera:
    """looks from `at` to `to`; the picture is upright, so the lens counts for its height"""
    def __init__(self, width, height):
        self.ratio = width / height
        c = bpy.data.cameras.new("camera")
        c.sensor_fit, c.sensor_height, c.clip_end = "VERTICAL", 36, 400
        self.o = link(bpy.data.objects.new("camera", c))
        bpy.context.scene.camera = self.o
        self.aim((0, -6, 1), (0, 0, .8))

    def aim(self, at, to, lens=50., focus=None, blur=0.):
        """blur: 0 all sharp, 1 a soft background"""
        at, to = Vector(at), Vector(to)
        self.at, self.to, self.lens = at, to, lens
        self.o.location = at
        self.o.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()
        c = self.o.data
        c.lens = lens
        c.dof.use_dof = blur > 0
        if blur > 0:
            c.dof.focus_distance = focus or (to - at).length
            c.dof.aperture_fstop = 2.8 / blur
        self.back = self.o.rotation_euler.to_matrix().transposed()

    def seen(self, p):
        """where a point of the scene lies in the picture: (x, y, distance); x and y from 0 at the lower left to 1"""
        q = self.back @ (Vector(p) - self.at)
        d = max(-q.z, 1e-6)
        k = self.lens / 36 / d
        return .5 + q.x * k / self.ratio, .5 + q.y * k, -q.z

    def point(self, x, y, distance):
        """the other way round: the point of the scene that lies at (x, y) of the picture"""
        k = distance * 36 / self.lens
        q = Vector(((x - .5) * k * self.ratio, (y - .5) * k, -distance))
        return self.at + self.back.transposed() @ q

    def height(self, distance):
        """how many metres the height of the picture shows at this distance"""
        return distance * 36 / self.lens


def sun(direction, power, c, angle=3.):
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = power, color(c)[:3], math.radians(angle)
    o = link(bpy.data.objects.new("sun", l))
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return o


def lamp(at, to, size, power, c, only=None, but=None, shadow=True):
    """a round soft light, like a big white umbrella. only, but: beginnings of names, ("house", "wall"): it lights only these things, or everything except them;
    they have to be built before. shadow=False: it brightens and nobody sees where it stands"""
    l = bpy.data.lights.new("lamp", "AREA")
    l.energy, l.color, l.shape, l.size, l.use_shadow = power, color(c)[:3], "DISK", size, shadow
    o = link(bpy.data.objects.new("lamp", l), at=at)
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    if only or but:
        names = only or but
        names = (names,) if isinstance(names, str) else tuple(names)
        o.light_linking.receiver_collection = group = bpy.data.collections.new("light")
        for q in bpy.data.objects:
            if q.type in ("MESH", "CURVE", "FONT", "CURVES") and q.name.startswith(names):
                group.objects.link(q)
        if not group.objects:
            raise ValueError(f"lamp(): nothing is called {' or '.join(names)}... yet: build it before the lamp")
        for q in group.collection_objects:
            q.light_linking.link_state = "INCLUDE" if only else "EXCLUDE"
    return o


def sky(c, power=1.):
    """light from all sides"""
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    b = w.node_tree.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = color(c), power
    return w


waiting, PATIENCE = None, 25.           # set by run.py: what to call when the first picture has taken so many seconds


def picture(path):
    """draws one picture. The first one of a new Blender takes minutes on a graphics chip, and nobody should think that it hangs"""
    global waiting
    hint, waiting = waiting and bpy.context.scene.cycles.device == "GPU" and threading.Timer(PATIENCE, waiting), None
    if hint:
        hint.daemon = True
        hint.start()
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if hint:
        hint.cancel()
