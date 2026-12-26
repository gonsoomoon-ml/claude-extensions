#!/usr/bin/env python3
"""Join the clips and the voice into the film, with its subtitles.

usage: python3 join.py [--film folder] [--music track.wav] [--silent]

writes  out/film.mp4          1920 x 1080, H.264 and AAC, plays in browsers, on phones, on YouTube and LinkedIn
        out/film.srt          subtitles: the text as written, clause by clause, timed by the spoken words
  --music    a track that is heard only in scenes where nobody speaks (title, chapter cards, end). Its license must allow the use
  --silent   a film without sound, to look at before anybody has recorded
Every line is brought to one loudness and the whole to -16 LUFS. A clip whose length does not fit the timeline stops the run.
Needs ffmpeg.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

VOICE, WHOLE, MUSIC = -20, -16, -23        # LUFS: each line before mixing, the film, the music where it is heard
SUBTITLE = 38                              # characters; clauses are joined while the subtitle stays this short
LIMIT = "aresample=192000,alimiter=limit=0.80:level=false:attack=4:release=60,aresample=48000"


def run(*args):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg stopped:\n" + "\n".join(r.stderr.splitlines()[-6:]))
    return r.stderr


def loudness(path, before=""):
    """(LUFS, highest peak in dB)"""
    r = run("-i", path, "-af", before + "ebur128=peak=true:framelog=quiet", "-f", "null", "-")
    r = r[r.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", r)[1]), float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r)[1])


def voice_level(path):
    """LUFS of one line. The meter needs 0.4 s of sound and says -70 to a shorter word, which would then be raised by 50 dB
    and push all the others down; said twenty times in a row, a short word is measured as well"""
    level = loudness(path)[0]
    if level <= -69:
        level = loudness(path, "aloop=loop=19:size=96000,")[0]
    if level <= -69:
        sys.exit(f"not joined; nothing is to be heard in {path}")
    return level


def frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return int(r.stdout.strip().strip(","))


def pieces(text, where):
    return [p.strip() for p in re.split(where, text) if p.strip()]


def subtitles(lines):
    """[[text, start, end]] in seconds of the film. lines: (moment of the film at which the scene begins, line)"""
    out = []
    for offset, l in lines:
        words, k = l["words"], 0
        written, spoken = pieces(l["text"], r"(?<=[.?!])\s+"), pieces(l["spoken"], r"(?<=[.?!])\s+")
        if len(written) != len(spoken):
            written, spoken = [l["text"]], [l["spoken"]]
        for sentence, said in zip(written, spoken):
            a, b = pieces(sentence, r"(?<=,)\s+"), pieces(said, r"(?<=,)\s+")
            if len(a) != len(b):
                a, b = [sentence], [said]
            row = []
            for clause, heard in zip(a, b):
                n = len(heard.split())
                start, end = words[k][1] + offset, words[k + n - 1][2] + offset
                k += n
                if row and len(row[-1][0]) + len(clause) <= SUBTITLE:
                    row[-1] = [row[-1][0] + " " + clause, row[-1][1], end]
                else:
                    row.append([clause, start, end])
            out += row
    for now, following in zip(out, out[1:]):      # long enough to read, never into the next one
        now[2] = min(max(now[2] + .25, now[1] + 1), following[1] - .02)
    return out


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--film", default=".")
    ap.add_argument("--music")
    ap.add_argument("--silent", action="store_true")
    a = ap.parse_args()
    t = json.load(open(os.path.join(a.film, "timeline.json"), encoding="utf-8"))
    fps, clips, wrong, voices, lines, cards, now = t["fps"], [], [], [], [], [], 0.0
    for name in t["order"]:
        scene, path = t["scenes"][name], os.path.join(a.film, "clips", name + ".mp4")
        want = round(scene["seconds"] * fps)
        if not os.path.exists(path):
            wrong.append(f"{name}: no clip")
        elif frames(path) != want:
            wrong.append(f"{name}: {frames(path)} frames, the timeline asks for {want}")
        clips.append(os.path.abspath(path))
        if not scene["lines"]:
            cards.append((now, want / fps))
        for l in scene["lines"]:
            lines.append((now, l))
            if l["voice"]:
                voices.append((os.path.join(a.film, l["voice"]), now + l["start"]))
            elif not a.silent:
                wrong.append(f"{l['id']}: no voice (--silent makes a film without sound)")
        now += want / fps
    if wrong:
        sys.exit("not joined; draw.py and timing.py put this right:\n  " + "\n  ".join(wrong))
    if not voices and not a.silent:
        sys.exit("not joined; no line has a voice. --silent makes a film without sound")
    os.makedirs(os.path.join(a.film, "out"), exist_ok=True)
    base = os.path.join(a.film, "out", "film")
    cues = subtitles(lines)
    with open(base + ".srt", "w", encoding="utf-8") as f:
        f.write("\n".join(f"{i}\n{stamp(s)} --> {stamp(e)}\n{words}\n" for i, (words, s, e) in enumerate(cues, 1)))
    color = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    picture = ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "10M", "-bufsize", "20M", "-profile:v", "high", "-level", "4.1", "-g", 2 * fps,
               "-pix_fmt", "yuv420p", "-r", fps, *color, "-movflags", "+faststart"]
    with tempfile.TemporaryDirectory() as tmp:
        listing = os.path.join(tmp, "clips.txt")
        with open(listing, "w", encoding="utf-8") as f:
            f.writelines("file '" + c.replace("'", "'\\''") + "'\n" for c in clips)
        film = ["-f", "concat", "-safe", "0", "-i", listing]
        if a.silent:
            run(*film, "-an", *picture, base + ".mp4")
            print(f"{base}.mp4: {now:.1f} s without sound, {len(cues)} subtitles")
            return
        with ThreadPoolExecutor(6) as pool:
            level = list(pool.map(voice_level, [file for file, _ in voices]))
        track, args, chain = os.path.join(tmp, "voices.wav"), [], []
        for k, (file, start) in enumerate(voices):
            args += ["-i", file]
            chain.append(f"[{k}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={VOICE - level[k]:.2f}dB,adelay={round(start * 48000)}S:all=1[v{k}]")
        run(*args, "-filter_complex", ";".join(chain) + ";" + "".join(f"[v{k}]" for k in range(len(voices))) + f"amix=inputs={len(voices)}:normalize=0[m]",
            "-map", "[m]", "-c:a", "pcm_f32le", track)
        gain = WHOLE - loudness(track)[0]
        for _ in range(3):      # the limiter takes a little loudness away: measured and given back
            trial = os.path.join(tmp, "trial.wav")
            run("-i", track, "-af", f"volume={gain:.2f}dB,{LIMIT}", "-c:a", "pcm_f32le", trial)
            got = loudness(trial)[0]
            if abs(got - WHOLE) < .15:
                break
            gain += WHOLE - got
        sound, chain = ["-i", track], [f"[1:a]volume={gain:.2f}dB[voice]"]
        if a.music and cards:
            sound += ["-i", a.music]
            up = MUSIC - loudness(a.music)[0]
            chain.append(f"[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={up:.2f}dB,asplit={len(cards)}" + "".join(f"[t{k}]" for k in range(len(cards))))
            for k, (start, d) in enumerate(cards):      # the track begins anew on every card and is gone before the next voice
                fade = min(1.0, d / 3)
                chain.append(f"[t{k}]atrim=end={d:.3f},afade=t=in:d=0.15,afade=t=out:st={d - fade:.3f}:d={fade:.3f},adelay={round(start * 48000)}S:all=1[c{k}]")
            chain.append("[voice]" + "".join(f"[c{k}]" for k in range(len(cards))) + f"amix=inputs={len(cards) + 1}:duration=longest:normalize=0[mix]")
        end = f"[{'mix' if a.music and cards else 'voice'}]{LIMIT},aformat=sample_fmts=fltp:channel_layouts=stereo,apad=whole_dur={now:.4f},atrim=end={now:.4f}[a]"
        run(*film, *sound, "-filter_complex", ";".join(chain + [end]), "-map", "0:v", "-map", "[a]", *picture, "-c:a", "aac", "-b:a", "160k", base + ".mp4")
    whole, peak = loudness(base + ".mp4")
    print(f"{base}.mp4: {int(now // 60)}:{now % 60:04.1f}, {os.path.getsize(base + '.mp4') / 1e6:.1f} MB, {len(clips)} scenes, {len(voices)} voices, {len(cues)} subtitles, "
          f"{whole:.1f} LUFS, peak {peak:.1f} dB")


if __name__ == "__main__":
    main()
