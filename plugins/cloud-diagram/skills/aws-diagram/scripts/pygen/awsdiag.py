"""awsdiag — programmatic SVG generator for the aws-diagram skill (AWS brand skin).

Encodes the skill's mandatory rules in code so a spec only supplies layout and text:
white paper, squid-ink text, smile-orange accent on 1-2 focal nodes, Amazon Ember type at the
presentation ramp (16px names / 15px sublabels / 14px arrow labels in the same Ember face), official AWS Architecture Icons
(icon-left nodes, group badges on zones), rounded orthogonal connectors (r=8), masked arrow labels,
optional bottom legend strip (only when the spec calls legend()), accessible <title>/<desc>. Korean text uses the Noto Sans KR / NanumBarunGothic
fallback in the font stack; finalize.py loads Noto Sans KR at PNG render time.

Flow mode (2.4.0), for diagrams where requests move in an order the reader should follow (see spec_flow_example.py):
flow() declares a named, colored route; path(d, flow=) draws its connectors thick in that color; step(n, flow=)
puts a numbered badge on the line, with an optional bold title. Canvas(..., target="slide") draws type one step
larger (18/16/15 px) and check() reports a canvas too large for names to land at 12 pt on a titled 16:9 slide;
tile() (icon above) and bare() (icon left) are borderless nodes that keep a slide diagram inside that budget.

Video and frames (2.5.0), for a figure shown full screen in a narrated video and built up one step at a time: Canvas(...,
target="video") is a 16:9 canvas drawn with the slide's type, checked for names that land at 28 px or more in a 1920 x 1080
frame, and exported at exactly 1920 x 1080 by build.py. frames=n (or (first, last)) on path(), label(), node(), zone() and
phase() makes an element part of frame n; build.py --frames writes one picture a frame: the current frame's elements as
drawn, the earlier ones faint, the later ones left out. phase() is a band with a large title behind a run of rows (a
sequence diagram's "sign in" / "order"). check() also reports a zone title wider than its zone.

Usage from a spec file (see spec_example.py):

    from awsdiag import Canvas, T
    def build(lang):
        t = lambda ko, en: T(lang, ko, en)
        c = Canvas(960, 560, "my-slug", t("제목", "Title"), t("한 문장 설명", "One-sentence description"), lang)
        c.node(40, 40, 240, 56, "Amazon S3", "raw/ · checkpoints/", icon="S3", kind="store")
        ...
        return [("my-slug", c)]

Asset paths resolve relative to this file: <skill>/assets/aws-icons, <skill>/assets/fonts/woff2,
<skill>/references/primitive-icons.md. Override with AWS_DIAGRAM_SKILL_DIR if the skill lives elsewhere.
"""
from __future__ import annotations
import html, math, os, pathlib, re, sys
from typing import NamedTuple

SKILL = pathlib.Path(os.environ.get("AWS_DIAGRAM_SKILL_DIR") or pathlib.Path(__file__).resolve().parents[2])
ICONS = SKILL / "assets/aws-icons"
FONTS = SKILL / "assets/fonts/woff2"
GENERIC_MD = SKILL / "references/primitive-icons.md"

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # <skill>/scripts
import finalize  # local() @font-face block shared with templates

# ---- style-guide.md tokens (AWS skin) ---------------------------------------------------------
PAPER = "#FFFFFF"; PAPER2 = "#F2F3F3"; INK = "#232F3E"; MUTED = "#545B64"; SOFT = "#7D8998"
RULE = "rgba(35,47,62,0.12)"; ACCENT = "#EC7211"; ACCENT_TINT = "rgba(255,153,0,0.10)"; LINK = "#0972D3"

SANS = "'Amazon Ember','Noto Sans KR','NanumBarunGothic','Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "'Amazon Ember Mono','Noto Sans KR','NanumGothicCoding',ui-monospace,monospace"

KIND = {  # node kind → (fill, stroke, dash)   [SKILL.md §5 node type → treatment]
    "step":     (PAPER, INK, None),
    "focal":    (ACCENT_TINT, ACCENT, None),
    "store":    ("rgba(35,47,62,0.05)", MUTED, None),
    "external": ("rgba(35,47,62,0.03)", "rgba(35,47,62,0.30)", None),
    "input":    ("rgba(84,91,100,0.10)", SOFT, None),
    "optional": ("rgba(35,47,62,0.02)", "rgba(35,47,62,0.20)", "4,3"),
    "security": ("rgba(236,114,17,0.05)", "rgba(236,114,17,0.50)", "4,4"),
}
# presentation ramp (output-spec.md §2): readable at doc width and when projected
NAME_SIZE = 16; SUB_SIZE = 15; LABEL_SIZE = 14; TAG_SIZE = 10; ZONE_SIZE = 14; LEGEND_SIZE = 12
ARROW = {"default": (MUTED, "arrow"), "accent": (ACCENT, "arrow-accent"), "link": (LINK, "arrow-link"), "soft": (SOFT, "arrow-soft")}
# Type ramp per target: (name, sublabel, arrow label, zone title). "slide" = a picture placed on a titled 16:9 slide.
RAMP = {"doc": (NAME_SIZE, SUB_SIZE, LABEL_SIZE, ZONE_SIZE), "slide": (18, 16, 15, 15), "video": (18, 16, 16, 15)}
# Border weight per target, in px: zone borders, boxed nodes and icon plates all use it. A slide picture is shown
# at about 0.7 pt per px (a 1400 px canvas across 960 pt), so a 1 px border lands under 0.7 pt and reads as weak
# or missing; 2 px lands at about 1.4 pt, the weight of the group borders in the AWS architecture deck.
BORDER = {"doc": 1, "slide": 2, "video": 2}
PLATE_STROKE = INK        # border of the square plate=True draws behind a monochrome icon
# Connector weight per target, px: (flow, dashed flow, structural, dashed structural), and the flow arrowhead (length,
# width). On a slide the flows stay clearly heavier than the 2 px borders they run beside, and the structural
# connectors do not thin out to a hairline.
LINE = {"doc": (2.5, 2, 1.2, 1.0), "slide": (3.5, 3, 1.6, 1.4), "video": (3.5, 3, 1.6, 1.4)}
FLOW_HEAD = {"doc": (12, 10), "slide": (15, 12), "video": (15, 12)}
# A video figure fills a 1920 x 1080 frame (2.5.0). Its names must land at 28 px or more there: a terminal demo's figures
# (2026-12-01) drawn at doc size on a 1920 x 1080 white frame filled half of it, and the viewer called them spacious.
VIDEO_FRAME = (1920, 1080); VIDEO_MIN_PX = 28
FRAME_FAINT = 0.28   # opacity of an earlier frame's elements in a frame picture
SLIDE_AREA = (960, 420)   # pt left for the picture on a 960 x 540 pt slide once the title has its band
SLIDE_MIN_PT = 12         # node names must land at this size or larger
# Flow colors: one per flow, shared by its connectors and its step badges. Each keeps a white badge number at
# >= 4.5:1, which is why orange and purple are deeper than the AWS category hues.
FLOW_COLORS = {"blue": "#0972D3", "green": "#1D8102", "orange": "#C7510A", "purple": "#7D45F0", "magenta": "#D6246E"}
MIN_CONTRAST = 4.5

# Friendly aliases → icon file. Anything not listed here resolves by file stem (see resolve_icon).
AWS = {
    "EC2": "service/Compute/Arch_Amazon-EC2_48.svg",
    "DCV": "service/Compute/Arch_Amazon-DCV_48.svg",
    "Lambda": "service/Compute/Arch_AWS-Lambda_48.svg",
    "CloudFront": "service/Networking-Content-Delivery/Arch_Amazon-CloudFront_48.svg",
    "VPC": "service/Networking-Content-Delivery/Arch_Amazon-Virtual-Private-Cloud_48.svg",
    "ALB": "service/Networking-Content-Delivery/Arch_Elastic-Load-Balancing_48.svg",
    "APIGateway": "service/Networking-Content-Delivery/Arch_Amazon-API-Gateway_48.svg",
    "SQS": "service/Application-Integration/Arch_Amazon-Simple-Queue-Service_48.svg",
    "SNS": "service/Application-Integration/Arch_Amazon-Simple-Notification-Service_48.svg",
    "EventBridge": "service/Application-Integration/Arch_Amazon-EventBridge_48.svg",
    "StepFunctions": "service/Application-Integration/Arch_AWS-Step-Functions_48.svg",
    "SecretsManager": "service/Security-Identity/Arch_AWS-Secrets-Manager_48.svg",
    "IAM": "service/Security-Identity/Arch_AWS-Identity-and-Access-Management_48.svg",
    "KMS": "service/Security-Identity/Arch_AWS-Key-Management-Service_48.svg",
    "Cognito": "service/Security-Identity/Arch_Amazon-Cognito_48.svg",
    "S3": "service/Storage/Arch_Amazon-Simple-Storage-Service_48.svg",
    "FSx": "service/Storage/Arch_Amazon-FSx-for-Lustre_48.svg",
    "EFS": "service/Storage/Arch_Amazon-EFS_48.svg",
    "EBS": "service/Storage/Arch_Amazon-Elastic-Block-Store_48.svg",
    "SageMaker": "service/Artificial-Intelligence/Arch_Amazon-SageMaker-AI_48.svg",
    "Bedrock": "service/Artificial-Intelligence/Arch_Amazon-Bedrock_48.svg",
    "AgentCore": "service/Artificial-Intelligence/Arch_Amazon-Bedrock-AgentCore_48.svg",
    "EKS": "service/Containers/Arch_Amazon-Elastic-Kubernetes-Service_48.svg",
    "ECS": "service/Containers/Arch_Amazon-Elastic-Container-Service_48.svg",
    "ECR": "service/Containers/Arch_Amazon-Elastic-Container-Registry_48.svg",
    "Fargate": "service/Containers/Arch_AWS-Fargate_48.svg",
    "DynamoDB": "service/Databases/Arch_Amazon-DynamoDB_48.svg",
    "RDS": "service/Databases/Arch_Amazon-RDS_48.svg",
    "Aurora": "service/Databases/Arch_Amazon-Aurora_48.svg",
    "ElastiCache": "service/Databases/Arch_Amazon-ElastiCache_48.svg",
    "IoTCore": "service/Internet-of-Things/Arch_AWS-IoT-Core_48.svg",
    "Greengrass": "service/Internet-of-Things/Arch_AWS-IoT-Greengrass_48.svg",
    "CodeBuild": "service/Developer-Tools/Arch_AWS-CodeBuild_48.svg",
    "CodePipeline": "service/Developer-Tools/Arch_AWS-CodePipeline_48.svg",
    "CDK": "service/Developer-Tools/Arch_AWS-Cloud-Development-Kit_48.svg",
    "AMP": "service/Management-Tools/Arch_Amazon-Managed-Service-for-Prometheus_48.svg",
    "AMG": "service/Management-Tools/Arch_Amazon-Managed-Grafana_48.svg",
    "SSM": "service/Management-Tools/Arch_AWS-Systems-Manager_48.svg",
    "CloudFormation": "service/Management-Tools/Arch_AWS-CloudFormation_48.svg",
    "CloudWatch": "service/Management-Tools/Arch_Amazon-CloudWatch_48.svg",
    "CloudTrail": "service/Management-Tools/Arch_AWS-CloudTrail_48.svg",
    "Kinesis": "service/Analytics/Arch_Amazon-Kinesis_48.svg",
    "Glue": "service/Analytics/Arch_AWS-Glue_48.svg",
    "Athena": "service/Analytics/Arch_Amazon-Athena_48.svg",
    "Redshift": "service/Analytics/Arch_Amazon-Redshift_48.svg",
    "OpenSearch": "service/Analytics/Arch_Amazon-OpenSearch-Service_48.svg",
    # resource-level icons
    "SSMParam": "resource/Management-Governance/Res_AWS-Systems-Manager_Parameter-Store_48.svg",
    "CWLogs": "resource/Management-Governance/Res_Amazon-CloudWatch_Logs_48.svg",
    "User": "resource/General-Icons/Res_User_48_Light.svg",
    "Users": "resource/General-Icons/Res_Users_48_Light.svg",
    "Internet": "resource/General-Icons/Res_Internet_48_Light.svg",
    "Server": "resource/General-Icons/Res_Server_48_Light.svg",
    "Client": "resource/General-Icons/Res_Client_48_Light.svg",
    "EC2Instance": "resource/Compute/Res_Amazon-EC2_Instance_48.svg",
    "EC2Instances": "resource/Compute/Res_Amazon-EC2_Instances_48.svg",
    "IGW": "resource/Networking-Content-Delivery/Res_Amazon-VPC_Internet-Gateway_48.svg",
    "NAT": "resource/Networking-Content-Delivery/Res_Amazon-VPC_NAT-Gateway_48.svg",
    "SMTrain": "resource/Artificial-Intelligence/Res_Amazon-SageMaker-AI_Train_48.svg",
    "SMModel": "resource/Artificial-Intelligence/Res_Amazon-SageMaker-AI_Model_48.svg",
    "ECRImage": "resource/Containers/Res_Amazon-Elastic-Container-Registry_Image_48.svg",
    "GGComponent": "resource/IoT/Res_AWS-IoT-Greengrass_Component_48.svg",
    "GGComponentML": "resource/IoT/Res_AWS-IoT-Greengrass_Component-Machine-Learning_48.svg",
    "GGNucleus": "resource/IoT/Res_AWS-IoT-Greengrass_Component-Nucleus_48.svg",
    "S3Bucket": "resource/Storage/Res_Amazon-Simple-Storage-Service_Bucket-With-Objects_48.svg",
    "LambdaFunction": "resource/Compute/Res_AWS-Lambda_Lambda-Function_48.svg",
    # Amazon Bedrock AgentCore resources (traced, see THIRD_PARTY_LICENSES.md); "AgentCore" alias = official service icon
    "AgentCoreRes": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_AgentCore_48.svg",
    "AIAgent": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_AI-Agent_48.svg",
    "AgentCoreRuntime": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Runtime_48.svg",
    "AgentCoreGateway": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Gateway_48.svg",
    "AgentCoreMemory": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Memory_48.svg",
    "AgentCoreIdentity": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Identity_48.svg",
    "AgentCoreObservability": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Observability_48.svg",
    "AgentCorePolicy": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Policy-Engine_48.svg",
    "AgentCoreEvaluations": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Evaluations_48.svg",
    "AgentCoreBrowser": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Browser-Tool_48.svg",
    "AgentCoreCodeInterpreter": "resource/Artificial-Intelligence/Res_Amazon-Bedrock-AgentCore_Code-Interpreter_48.svg",
}
GROUP = {  # zone kind → (border, dash, badge file)   [primitive-aws-icons.md § group conventions]
    "cloud":      ("#242F3E", None, "group/AWS-Cloud_32.svg"),
    "account":    ("#E7157B", None, "group/AWS-Account_32.svg"),
    "region":     ("#00A4A6", "4,4", "group/Region_32.svg"),
    "vpc":        ("#8C4FFF", None, "group/Virtual-private-cloud-VPC_32.svg"),
    "public":     ("#7AA116", None, "group/Public-subnet_32.svg"),
    "private":    ("#00A4A6", None, "group/Private-subnet_32.svg"),
    "ec2":        ("#ED7100", None, "group/EC2-instance-contents_32.svg"),
    "greengrass": ("#7AA116", None, "group/AWS-IoT-Greengrass-Deployment_32.svg"),
    "server":     ("#7D8998", None, "group/Server-contents_32.svg"),
    "corporate":  ("#7D8998", None, "group/Corporate-data-center_32.svg"),
    "autoscaling": ("#ED7100", "4,4", "group/Auto-Scaling-group_32.svg"),
}

WARNINGS: list[str] = []   # build.py reads this; every entry is a label wider than its box


def _warn(msg: str) -> None:
    WARNINGS.append(msg); print("WARN " + msg, file=sys.stderr)


def min_node_w(name: str, sub: str | None = None, icon: bool = True, h: int = 64, name_size: int = NAME_SIZE, sub_size: int = SUB_SIZE) -> int:
    """Smallest node width (4px grid) that fits `name` and `sub` with the icon-left pattern at height `h`."""
    names = name if isinstance(name, list) else [name]
    tw = max([text_w(n, name_size) for n in names] + ([text_w(sub, sub_size)] if sub else [0]))
    isz = (32 if h >= 64 else (24 if h >= 48 else 16)) if icon else 0
    pad = (10 + isz + 10 + 8) if icon else 16
    return int(-(-(tw + pad) // 4) * 4)


ATTACH_PAD = 6   # connectors stop this far from a borderless node's icon / text


class Box(NamedTuple):
    """Where connectors attach to a borderless node: path ends go on left/right (or top/bottom) of this box."""
    left: float
    right: float
    top: float
    bottom: float
    cx: float
    cy: float


def tile_w(name: str, sub: str | None = None, size: int = 48, name_size: int = NAME_SIZE, sub_size: int = SUB_SIZE) -> int:
    """Width a tile() needs: the icon or its widest text line. Space neighbours by this, not by the icon."""
    return math.ceil(max(size, text_w(name, name_size), text_w(sub, sub_size) if sub else 0))


def bare_w(name: str, sub: str | None = None, size: int = 36, name_size: int = NAME_SIZE, sub_size: int = SUB_SIZE, plate: bool = False) -> int:
    """Width a bare() needs: icon + 10 px gap + its widest text line (plate=True: the text starts ATTACH_PAD further right)."""
    return size + 10 + (ATTACH_PAD if plate else 0) + math.ceil(max(text_w(name, name_size), text_w(sub, sub_size) if sub else 0))


_svg_cache: dict[str, tuple[str, float]] = {}
_icon_index: dict[str, pathlib.Path] | None = None


def resolve_icon(name: str) -> pathlib.Path:
    """Alias (AWS dict) → path; otherwise match a file stem anywhere under assets/aws-icons.

    Accepts 'S3', 'Arch_Amazon-EC2_48', 'Amazon-EC2', 'Res_Amazon-EC2_Instance_48', or a relative path.
    """
    global _icon_index
    if name in AWS:
        return ICONS / AWS[name]
    if "/" in name:
        p = ICONS / name
        if p.exists(): return p
    if _icon_index is None:
        _icon_index = {}
        for p in ICONS.rglob("*.svg"):
            stem = p.stem
            for key in (stem, re.sub(r"^(Arch_|Res_)", "", stem), re.sub(r"^(Arch_|Res_)|_(48|32)(_Light|_Dark)?$", "", stem)):
                _icon_index.setdefault(key, p)
    if name in _icon_index:
        return _icon_index[name]
    raise KeyError(f"unknown AWS icon '{name}'. Add an alias in awsdiag.AWS or use a stem from assets/aws-icons/INDEX.md")


def _inner_g(path: pathlib.Path) -> tuple[str, float]:
    """Return (inner markup, viewBox size) of an icon SVG with ids stripped so many copies can share a document."""
    key = str(path)
    if key not in _svg_cache:
        s = path.read_text()
        s = re.sub(r"<\?xml[^>]*\?>", "", s); s = re.sub(r"<title>.*?</title>", "", s, flags=re.S)
        m = re.search(r"<svg([^>]*)>(.*)</svg>", s, flags=re.S)
        vb = re.search(r'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', m.group(1))
        size = float(vb.group(1)) if vb else 64.0
        body = re.sub(r'\s+id="[^"]*"', "", m.group(2))
        _svg_cache[key] = (body.strip(), size)
    return _svg_cache[key]


def aws_icon(name: str, x: float, y: float, size: int = 24) -> str:
    """Official icon, unmodified and uncolored, scaled to `size` px at (x, y)."""
    body, vb = _inner_g(resolve_icon(name))
    return f'<g transform="translate({x},{y}) scale({size / vb:.4f})" aria-hidden="true">{body}</g>'


def group_badge(kind: str, x: float, y: float, size: int = 24) -> str:
    body, vb = _inner_g(ICONS / GROUP[kind][2])
    return f'<g transform="translate({x},{y}) scale({size / vb:.3f})" aria-hidden="true">{body}</g>'


_generic: dict[str, str] = {}


def generic_icon(name: str, x: float, y: float, size: int = 24, color: str = INK) -> str:
    """Monochrome icon from references/primitive-icons.md (robot, python, docker, kubernetes, file, ...)."""
    if not _generic:
        txt = GENERIC_MD.read_text()
        for m in re.finditer(r"^### (\S+)\n.*?```svg\n(.*?)\n```", txt, flags=re.S | re.M):
            _generic[m.group(1)] = m.group(2)
    if name not in _generic:
        raise KeyError(f"unknown generic icon '{name}'. See references/primitive-icons.md headings")
    svg = re.sub(r"<title>.*?</title>", "", _generic[name])
    svg = svg.replace("<svg ", f'<svg x="{x}" y="{y}" style="color:{color}" ', 1)
    svg = re.sub(r'width="24" height="24"', f'width="{size}" height="{size}"', svg, count=1)
    return svg


def is_aws_icon(name: str) -> bool:
    try:
        resolve_icon(name); return True
    except KeyError:
        return False


def _icon(name: str, x: float, y: float, size: int, color: str = INK) -> str:
    return aws_icon(name, x, y, size) if is_aws_icon(name) else generic_icon(name, x, y, size, color)


def _num(v: float) -> float | int:
    """176.0 -> 176, so coordinates print without a trailing .0"""
    return int(v) if float(v).is_integer() else v


def white_contrast(color: str) -> float:
    """WCAG contrast ratio of white text on a #RRGGBB color."""
    lin = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(color[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def is_cjk(ch: str) -> bool:
    o = ord(ch)
    return (0xAC00 <= o <= 0xD7A3) or (0x3130 <= o <= 0x318F) or (0x4E00 <= o <= 0x9FFF) or (0x3000 <= o <= 0x303F)


def text_w(s: str, size: float, mono: bool = False) -> float:
    """Conservative width estimate (no font metrics at build time). Mono over-estimates by ~10px on long strings."""
    w = 0.0
    for ch in s:
        if is_cjk(ch): w += size * 1.0
        elif ch in "il.,:;'| ": w += size * (0.6 if mono else 0.3)
        elif ch.isupper() or ch.isdigit(): w += size * (0.6 if mono else 0.66)
        else: w += size * (0.6 if mono else 0.54)
    return w


def _polyline(d: str) -> list[tuple[float, float]]:
    """Anchor points of an orthogonal path string (M/H/V/L/Q); curve control points are skipped."""
    pts: list[tuple[float, float]] = []; x = y = 0.0
    for cmd, args in re.findall(r"([MHVLQ])\s*([-\d.,\s]*)", d):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", args)]
        if cmd == "M" or cmd == "L": x, y = nums[0], nums[1]
        elif cmd == "H": x = nums[0]
        elif cmd == "V": y = nums[0]
        elif cmd == "Q": x, y = nums[2], nums[3]
        pts.append((x, y))
    return pts


class Canvas:
    """One diagram. Paint order: zones → arrows → labels → nodes → overlay → legend (SKILL.md §6)."""

    def __init__(self, w: int, h: int, slug: str, title: str, desc: str, lang: str = "en", target: str = "doc"):
        """target="doc" (default) keeps the presentation ramp; target="slide" draws type one step larger and
        check() then reports a canvas too large for names to land at 12 pt on a titled 16:9 slide."""
        if target not in RAMP:
            raise ValueError(f"unknown target '{target}'. Use one of {sorted(RAMP)}")
        self.w, self.h, self.slug, self.title, self.desc, self.lang, self.target = w, h, slug, title, desc, lang, target
        self.name_size, self.sub_size, self.label_size, self.zone_size = RAMP[target]
        self.border_w = BORDER[target]; self.line_w = LINE[target]
        self.zones: list[str] = []; self.arrows: list[str] = []; self.nodes: list[str] = []
        self.labels: list[str] = []; self.overlay: list[str] = []; self.legend_items: list = []
        self._rects: list[tuple] = []; self._zrects: list[tuple] = []; self._ends: list[tuple] = []; self._lifelines: list[float] = []
        self._boxes: list[tuple] = []   # full extent of each node (icon + text), parallel to _rects (= where connectors attach)
        self.flows: dict[str, tuple[str, str, int]] = {}      # key -> (title, color, marker number)
        self._flow_lines: dict[str, list] = {}                 # key -> polylines of its connectors
        self.steps: list[dict] = []                            # badges, in call order
        self._key_end = 0.0                                    # right end of the steps_key() row, if drawn
        self._zlabels: list[tuple] = []                        # (x, w, title x, title) of each titled zone (2.5.0)
        self.frame_count = 0                                   # the highest frame any element is part of (2.5.0)

    # ---- zones -----------------------------------------------------------
    def zone(self, x, y, w, h, label: str | None = None, kind: str = "generic", icon: str | None = None, color: str | None = None,
             frames=None):
        """AWS group container (kind in GROUP: cloud/vpc/public/private/ec2/...) or kind="generic" (rounded box,
        optional icon) for any other grouping such as a cluster, a service, a team, or a phase. Every zone has a
        solid, opaque border at the canvas border weight. A generic zone's border is the neutral gray of the AWS
        generic group, or color="#RRGGBB"; an AWS group keeps its identity color."""
        if kind != "generic" and kind not in GROUP:
            raise KeyError(f"unknown zone kind '{kind}'. Use one of {sorted(GROUP)} or 'generic'")
        if color is not None:
            if kind != "generic":
                raise ValueError(f"zone kind '{kind}' keeps its identity border color; color= is for kind='generic'")
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
                raise ValueError(f"zone border color '{color}' is not #RRGGBB")
        self._zrects.append((x, y, w, h, label or kind)); bw = self.border_w
        mark = len(self.zones)
        if kind in GROUP:
            border, dash, _ = GROUP[kind]
            dsh = f' stroke-dasharray="{dash if bw == 1 else f"{4 * bw},{3 * bw}"}"' if dash else ""
            self.zones.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{border}" stroke-width="{bw}"{dsh}/>')
            self.zones.append(group_badge(kind, x, y, 28))
            if label:
                self.zones.append(f'<text x="{x+36}" y="{y+19}" fill="{INK}" font-size="{self.zone_size}" font-weight="600" font-family="{SANS}">{esc(label)}</text>')
                self._zlabels.append((x, w, x + 36, label))
        else:
            self.zones.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="rgba(35,47,62,0.02)" stroke="{color or SOFT}" stroke-width="{bw}"/>')
            lx = x + 12
            if icon:
                self.zones.append(_icon(icon, x + 8, y + 6, 24, MUTED)); lx = x + 40
            if label:
                self.zones.append(f'<text x="{lx}" y="{y+21}" fill="{INK}" font-size="{self.zone_size}" font-weight="600" font-family="{SANS}">{esc(label)}</text>')
                self._zlabels.append((x, w, lx, label))
        self._frame_tail(self.zones, mark, frames)

    def flow(self, key: str, title: str, color: str = "blue"):
        """Declare a flow: one named, colored route through the diagram (sign in, call the model, ...).
        Draw its connectors with path(d, flow=key) and number them with step(n, flow=key).
        color is a FLOW_COLORS name, or #RRGGBB (check() then verifies white badge numbers stay readable on it)."""
        if color.startswith("#"):
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
                raise ValueError(f"flow color '{color}' is not #RRGGBB")
        elif color not in FLOW_COLORS:
            raise KeyError(f"unknown flow color '{color}'. Use one of {sorted(FLOW_COLORS)} or #RRGGBB")
        self.flows[key] = (title, FLOW_COLORS.get(color, color), self.flows[key][2] if key in self.flows else len(self.flows) + 1)

    def path(self, d: str, style: str = "default", dashed: bool = False, head: bool = True, width: float | None = None, flow: str | None = None,
             frames=None):
        """Connector. style in ARROW (default/accent/link/soft); dashed = optional/async/return.
        flow=key draws it as part of that flow: thick, in the flow's color, with a matching arrowhead."""
        pl = _polyline(d); self._ends.append(pl)
        if flow is not None:
            if flow not in self.flows:
                raise KeyError(f"unknown flow '{flow}'. Declare it first: c.flow('{flow}', title, color)")
            _, color, num = self.flows[flow]; self._flow_lines.setdefault(flow, []).append(pl)
            sw = width or self.line_w[1 if dashed else 0]
            dash = f' stroke-dasharray="{"7,5" if self.target == "doc" else "10,7"}"' if dashed else ""
            mk = f' marker-end="url(#flow-{num})"' if head else ""
            self.arrows.append(self._framed(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{dash}{mk}/>', frames)); return
        color, marker = ARROW[style]
        sw = width or self.line_w[3 if dashed else 2]
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        mk = f' marker-end="url(#{marker})"' if head else ""
        self.arrows.append(self._framed(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{dash}{mk}/>', frames))

    def label(self, x, y, text: str, *, anchor: str = "middle", size: int | None = None, color: str = MUTED, frames=None):
        """Arrow label at (x, baseline y) on an opaque paper mask; anchor/size/color are keyword-only.
        Sublabel style one px smaller: Amazon Ember 400, muted (SKILL.md §5), so it reads at doc width.
        Horizontal arrow at Y: label(mid_x, Y - 12, "TEXT"). Vertical arrow at X: label(X + 16, y, "TEXT", anchor="start").
        Keep the mask on open canvas: nodes paint later and would clip it."""
        size = size or self.label_size
        lines = text.split("\n"); lh = size + 3
        mw = max(text_w(l, size) for l in lines) + 8
        top = y - size - 1 - (len(lines) - 1) * lh
        mx = x - mw / 2 if anchor == "middle" else (x - 4 if anchor == "start" else x - mw + 4)
        mark = len(self.labels)
        self.labels.append(f'<rect x="{mx:.0f}" y="{top:.0f}" width="{mw:.0f}" height="{len(lines)*lh + 2}" rx="2" fill="{PAPER}"/>')
        for i, l in enumerate(lines):
            yy = y - (len(lines) - 1 - i) * lh
            self.labels.append(f'<text x="{x}" y="{yy}" fill="{color}" font-size="{size}" font-family="{SANS}" text-anchor="{anchor}">{esc(l)}</text>')
        self._frame_tail(self.labels, mark, frames)

    # ---- frames (2.5.0) ----------------------------------------------------
    def _frame_range(self, frames) -> tuple[int, int] | None:
        if frames is None:
            return None
        if isinstance(frames, int) and not isinstance(frames, bool):
            a, b = frames, frames
        elif isinstance(frames, (tuple, list)) and len(frames) == 2:
            a, b = frames
        else:
            a = b = None
        if not (type(a) is int and type(b) is int and 1 <= a <= b):
            raise ValueError(f"frames must be a frame number >= 1 or (first, last), got {frames!r}")
        self.frame_count = max(self.frame_count, b)
        return a, b

    def _framed(self, svg: str, frames) -> str:
        """Wrap one element in a frame group: shown as drawn in frames first..last, faint after, left out before."""
        r = self._frame_range(frames)
        return svg if r is None else f'<g data-frame="{r[0]}-{r[1]}">{svg}</g>'

    def _frame_tail(self, items: list[str], mark: int, frames) -> None:
        """Join what was appended to `items` since `mark` into one frame group (a label's mask and lines, a zone's parts)."""
        if frames is None or len(items) == mark:
            self._frame_range(frames)
            return
        items[mark:] = [self._framed("\n".join(items[mark:]), frames)]

    def phase(self, x, y, w, h, title: str, *, size: int = 24, frames=None):
        """A band behind a run of rows with a large title at its top left (2.5.0): a sequence diagram's \"sign in\" and
        \"order\". Give frames=(first, last) to show it from its first row's frame and fade it once its rows are over.
        Leave size + 16 px above the band's first row for the title."""
        mark = len(self.zones)
        self.zones.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="rgba(35,47,62,0.03)" stroke="{RULE}" stroke-width="{self.border_w}"/>')
        self._frame_tail(self.zones, mark, frames)
        # the title paints with the labels, on a paper mask, so a lifeline that crosses the band does not cross it
        mark, tw = len(self.labels), text_w(title, size) * 1.1
        self.labels.append(f'<rect x="{x + 10}" y="{y + 6}" width="{tw + 12:.0f}" height="{size + 8}" rx="3" fill="{PAPER}"/>')
        self.labels.append(f'<text x="{x + 16}" y="{y + size + 8}" fill="{INK}" font-size="{size}" font-weight="700" font-family="{SANS}">{esc(title)}</text>')
        self._frame_tail(self.labels, mark, frames)

    # ---- nodes -----------------------------------------------------------
    def node(self, x, y, w, h, name, sub: str | None = None, icon: str | None = None, kind: str = "step",
             tag: str | None = None, name_size: int | None = None, sub_size: int | None = None, icon_color: str = INK, frames=None):
        """Block node: name (1 line, or list for 2) + optional one-line sublabel (same Ember family, one px smaller, weight 400, muted). icon: AWS alias/stem or generic name."""
        fill, stroke, dash = KIND[kind]
        self._rects.append((x, y, w, h, name if isinstance(name, str) else " / ".join(name))); self._boxes.append(self._rects[-1])
        dsh = f' stroke-dasharray="{dash}"' if dash else ""
        name_size = name_size or self.name_size
        p = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{PAPER}"/>',
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="{self.border_w}"{dsh}/>']
        ss = sub_size or self.sub_size
        names = name if isinstance(name, list) else [name]
        block = len(names) * (name_size + 4) + ((ss + 4) if sub else 0) + ((TAG_SIZE + 4) if tag else 0)
        if icon:
            isz = 32 if h >= 64 else (24 if h >= 48 else 16)
            p.append(_icon(icon, x + 10, y + (h - isz) // 2, isz, icon_color))
            tx, anchor, avail = x + 10 + isz + 10, "start", w - (10 + isz + 10) - 8
        else:
            tx, anchor, avail = x + w / 2, "middle", w - 16
        by = y + h / 2 - block / 2 + name_size - 1
        if tag:
            p.append(f'<text x="{tx:.0f}" y="{by - name_size + TAG_SIZE + 1:.0f}" fill="{SOFT}" font-size="{TAG_SIZE}" font-family="{MONO}" text-anchor="{anchor}" letter-spacing="0.08em">{esc(tag)}</text>')
            by += TAG_SIZE + 4
        for l in names:
            if text_w(l, name_size) > avail: _warn(f"name [{self.slug}-{self.lang}] '{l}' needs w>={min_node_w(l, None, bool(icon), h, name_size)} (box {w}, text {text_w(l, name_size):.0f} > {avail:.0f} avail)")
        if sub and text_w(sub, ss) > avail: _warn(f"sub  [{self.slug}-{self.lang}] '{sub}' needs w>={min_node_w('', sub, bool(icon), h, name_size, ss)} (box {w}, text {text_w(sub, ss):.0f} > {avail:.0f} avail)")
        for i, l in enumerate(names):
            p.append(f'<text x="{tx:.0f}" y="{by + i*(name_size+4):.0f}" fill="{INK}" font-size="{name_size}" font-weight="600" font-family="{SANS}" text-anchor="{anchor}">{esc(l)}</text>')
        if sub:
            p.append(f'<text x="{tx:.0f}" y="{by + (len(names)-1)*(name_size+4) + ss + 5:.0f}" fill="{MUTED}" font-size="{ss}" font-family="{SANS}" text-anchor="{anchor}">{esc(sub)}</text>')
        self.nodes.append(self._framed("\n".join(p), frames))

    def _plate(self, x: float, y: float, side: float, focal: bool) -> str:
        """The bordered square behind a borderless node's icon: accent for the focal node, ink for plate=True."""
        fill, stroke = KIND["focal"][:2] if focal else (PAPER, PLATE_STROKE)
        sw = max(1.5, self.border_w) if focal else self.border_w
        under = f'<rect x="{x:g}" y="{y:g}" width="{side:g}" height="{side:g}" rx="10" fill="{PAPER}"/>' if focal else ""
        return under + f'<rect x="{x:g}" y="{y:g}" width="{side:g}" height="{side:g}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}"/>'

    def tile(self, cx, y, name: str, sub: str | None = None, icon: str | None = None, *, size: int = 48, focal: bool = False, plate: bool = False) -> Box:
        """Borderless node, icon above and text below, centred on `cx` with the icon's top at `y`.
        Narrower than node() (width = tile_w()), taller (icon + two text lines): use it for the main path of a
        slide diagram. An AWS service icon is a filled square and needs no box. A monochrome icon (a pod, a server)
        is an outline: plate=True draws a bordered square behind it, ATTACH_PAD outside the icon, so it reads as a
        box too. focal=True draws that square in the accent instead. Returns the Box connectors attach to (the icon
        plus ATTACH_PAD = the plate's edges); the text hangs below it, so run connectors left/right/top, not from
        the bottom."""
        ns, ss = self.name_size, self.sub_size
        w = tile_w(name, sub, size, ns, ss); half = size / 2; boxed = focal or plate
        box = Box(*map(_num, (cx - half - ATTACH_PAD, cx + half + ATTACH_PAD, y, y + size, cx, y + half)))
        name_y = y + size + ns + 6; sub_y = name_y + ss + 5   # the same baseline with or without a plate: labels of one row line up
        self._rects.append((box.left, y, box.right - box.left, size, name))
        top = y - ATTACH_PAD if boxed else y; left = min(cx - w / 2, box.left) if boxed else cx - w / 2
        self._boxes.append((left, top, max(w, box.right - box.left) if boxed else w, (sub_y if sub else name_y) + 4 - top, name))
        p = []
        if boxed: p.append(self._plate(box.left, y - ATTACH_PAD, size + 2 * ATTACH_PAD, focal))
        if icon: p.append(_icon(icon, _num(cx - half), y, size))
        p.append(f'<text x="{cx:g}" y="{name_y:g}" fill="{INK}" font-size="{ns}" font-weight="600" font-family="{SANS}" text-anchor="middle">{esc(name)}</text>')
        if sub: p.append(f'<text x="{cx:g}" y="{sub_y:g}" fill="{MUTED}" font-size="{ss}" font-family="{SANS}" text-anchor="middle">{esc(sub)}</text>')
        self.nodes.append("\n".join(p)); return box

    def bare(self, x, y, name: str, sub: str | None = None, icon: str | None = None, *, size: int = 36, plate: bool = False) -> Box:
        """Borderless node, icon left and text right; (x, y) is the icon's top-left. As wide as node() but only
        `size` tall: use it for supporting services in a row and for background workers. plate=True draws a
        bordered square behind a monochrome icon (see tile()) and starts the text ATTACH_PAD further right.
        Returns the Box connectors attach to (icon and text plus ATTACH_PAD)."""
        ns, ss = self.name_size, self.sub_size; pad = ATTACH_PAD if plate else 0
        w = bare_w(name, sub, size, ns, ss, plate)
        box = Box(*map(_num, (x - ATTACH_PAD, x + w + ATTACH_PAD, y, y + size, x + w / 2, y + size / 2)))
        block = ns + ((ss + 5) if sub else 0)
        name_y = y + size / 2 - block / 2 + ns - 2; top = min(y - pad, name_y - ns); bottom = max(y + size + pad, name_y + ((ss + 5) if sub else 0) + 4)
        self._rects.append((box.left, y, box.right - box.left, size, name))
        self._boxes.append((x - pad, top, w + pad, bottom - top, name))
        p = [self._plate(x - pad, y - pad, size + 2 * pad, False)] if plate else []
        if icon: p.append(_icon(icon, x, y, size))
        tx = x + size + 10 + pad
        p.append(f'<text x="{tx:g}" y="{name_y:g}" fill="{INK}" font-size="{ns}" font-weight="600" font-family="{SANS}">{esc(name)}</text>')
        if sub: p.append(f'<text x="{tx:g}" y="{name_y + ss + 5:g}" fill="{MUTED}" font-size="{ss}" font-family="{SANS}">{esc(sub)}</text>')
        self.nodes.append("\n".join(p)); return box

    def stack(self, x, y, w, h, *args, depth: int = 2, **kw):
        """Node with `depth` offset ghost outlines behind it (a set of similar things: replicas, workers)."""
        kind = kw.get("kind", "step"); stroke = KIND[kind][1]
        for i in range(depth, 0, -1):
            self.nodes.append(f'<rect x="{x+4*i}" y="{y-4*i}" width="{w}" height="{h}" rx="6" fill="{PAPER}" stroke="{stroke}" stroke-opacity="{0.55 - 0.15*i:.2f}" stroke-width="1"/>')
        self.node(x, y, w, h, *args, **kw)

    def decision(self, cx, cy, w, h, text: str, kind: str = "step"):
        """Flowchart decision diamond centered at (cx, cy)."""
        fill, stroke, _ = KIND[kind]
        self._rects.append((cx - w / 2, cy - h / 2, w, h, text)); self._boxes.append(self._rects[-1])
        pts = f"{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}"
        self.nodes.append(f'<polygon points="{pts}" fill="{PAPER}"/><polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{self.border_w}"/>')
        self.nodes.append(f'<text x="{cx}" y="{cy+4}" fill="{INK}" font-size="12" font-family="{MONO}" text-anchor="middle">{esc(text)}</text>')

    def lifeline(self, x, y1, y2):
        """Sequence-diagram lifeline (dashed vertical) painted with zones, behind everything."""
        self._lifelines.append(x)
        self.zones.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{SOFT}" stroke-width="1" stroke-dasharray="4,4"/>')

    def note(self, x, y, text: str, anchor: str = "middle", size: int = 12, color: str = MUTED):
        """Free mono annotation painted above nodes (multi-line with \\n)."""
        for i, l in enumerate(text.split("\n")):
            self.overlay.append(f'<text x="{x}" y="{y + i*(size+4)}" fill="{color}" font-size="{size}" font-family="{MONO}" text-anchor="{anchor}">{esc(l)}</text>')

    def legend(self, items):
        """Optional bottom strip, drawn only when a spec calls this (default: no legend; icons and sublabels
        carry the meaning). items: [(key, text)] where key is a KIND name, 'arrow', 'arrow:accent', 'arrow-dashed',
        'arrow:link-dashed', an AWS icon alias, or a generic icon name. Reserve ~56px of extra canvas height."""
        self.legend_items = items

    # ---- numbered steps ----------------------------------------------------
    def _badge(self, n: int, x: float, y: float, color: str, r: int) -> list[str]:
        return [f'<circle cx="{x:g}" cy="{y:g}" r="{r + 3}" fill="{PAPER}"/>',
                f'<circle cx="{x:g}" cy="{y:g}" r="{r}" fill="{color}"/>',
                f'<text x="{x:g}" y="{y + (self.name_size - 2) * 0.36:.1f}" fill="#FFFFFF" font-size="{self.name_size - 2}" font-weight="700" font-family="{SANS}" text-anchor="middle">{n}</text>']

    def step(self, n: int, x: float | None = None, y: float | None = None, *, flow: str, title: bool | str = False,
             side: str = "right", desc: str | None = None):
        """Numbered badge for step `n` of a flow: a filled circle in the flow's color with a white number.
        Numbers give the reading order across the whole diagram (1..N); the color says which flow a step is in.
        (x, y) must lie on a straight run of that flow's connector; leave them out to take the middle of its first
        straight run. title=True writes the flow title beside the badge, a string writes that instead
        (side: right / left / above / below). desc is one line for steps_key() and steps_text()."""
        if flow not in self.flows:
            raise KeyError(f"unknown flow '{flow}'. Declare it first: c.flow('{flow}', title, color)")
        if side not in ("right", "left", "above", "below"):
            raise ValueError(f"unknown side '{side}'. Use right, left, above or below")
        ftitle, color, _ = self.flows[flow]; r = round(self.name_size * 0.78); size = self.name_size
        if x is None or y is None:
            runs = [(a, b) for pl in self._flow_lines.get(flow, []) for a, b in zip(pl, pl[1:]) if a[0] == b[0] or a[1] == b[1]]
            if not runs:
                raise ValueError(f"step {n}: flow '{flow}' has no connector yet. Draw path(d, flow='{flow}') first or pass x, y")
            long_enough = [s for s in runs if abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]) >= 6 * r]
            (ax, ay), (bx, by) = (long_enough or runs)[0]
            x, y = (ax + bx) / 2, (ay + by) / 2
        text = title if isinstance(title, str) else ftitle
        st = {"n": n, "x": x, "y": y, "r": r, "flow": flow, "text": text, "desc": desc, "title_box": None}
        self.overlay += self._badge(n, x, y, color, r)
        if title:
            tw = text_w(text, size); gap = r + 8
            if side == "right":   tx, ty, anchor, left = x + gap, y + size * 0.36, "start", x + gap
            elif side == "left":  tx, ty, anchor, left = x - gap, y + size * 0.36, "end", x - gap - tw
            elif side == "above": tx, ty, anchor, left = x, y - gap, "middle", x - tw / 2
            else:                 tx, ty, anchor, left = x, y + gap + size * 0.8, "middle", x - tw / 2
            st["title_box"] = (left, ty - size, tw, size + 5)
            self.overlay.append(f'<rect x="{left - 4:.0f}" y="{ty - size:.0f}" width="{tw + 8:.0f}" height="{size + 5}" rx="3" fill="{PAPER}"/>')
            self.overlay.append(f'<text x="{tx:.0f}" y="{ty:.0f}" fill="{INK}" font-size="{size}" font-weight="700" font-family="{SANS}" text-anchor="{anchor}">{esc(text)}</text>')
        self.steps.append(st)

    def steps_key(self, x: float, y: float, gap: int = 40):
        """Optional key: every step in number order on one row at baseline-centre `y`, badge + bold title
        (+ muted description). Use it when titles do not fit beside the badges; reserve ~40 px of canvas height."""
        size = self.name_size; cx = x
        for st in sorted(self.steps, key=lambda s: s["n"]):
            r = st["r"]; color = self.flows[st["flow"]][1]
            self.overlay += self._badge(st["n"], cx + r, y, color, r); cx += 2 * r + 8
            self.overlay.append(f'<text x="{cx:.0f}" y="{y + size * 0.36:.1f}" fill="{INK}" font-size="{size}" font-weight="700" font-family="{SANS}">{esc(st["text"])}</text>')
            cx += text_w(st["text"], size)
            if st["desc"]:
                self.overlay.append(f'<text x="{cx + 8:.0f}" y="{y + size * 0.36:.1f}" fill="{MUTED}" font-size="{self.sub_size}" font-family="{SANS}">{esc(st["desc"])}</text>')
                cx += 8 + text_w(st["desc"], self.sub_size)
            cx += gap
        self._key_end = cx - gap

    def steps_text(self) -> str:
        """The steps as a numbered list ("1. Title: description"), for the slide's text box or the prose under the figure."""
        return "\n".join(f'{st["n"]}. {st["text"]}' + (f': {st["desc"]}' if st["desc"] else "") for st in sorted(self.steps, key=lambda s: s["n"]))

    # ---- connectors (all orthogonal, r=8 quarter arcs) -------------------
    @staticmethod
    def hline(x1, y, x2): return f"M {x1},{y} H {x2}"
    @staticmethod
    def vline(x, y1, y2): return f"M {x},{y1} V {y2}"

    @staticmethod
    def elbow_hvh(x1, y1, x2, y2, mid=None, r=8):
        """Horizontal → vertical → horizontal; `mid` = x of the vertical leg."""
        mid = (x1 + x2) / 2 if mid is None else mid
        sx = 1 if x2 > x1 else -1; sy = 1 if y2 > y1 else -1
        if y1 == y2: return f"M {x1},{y1} H {x2}"
        return (f"M {x1},{y1} H {mid - sx*r} Q {mid},{y1} {mid},{y1 + sy*r} V {y2 - sy*r} Q {mid},{y2} {mid + sx*r},{y2} H {x2}")

    @staticmethod
    def elbow_vhv(x1, y1, x2, y2, mid=None, r=8):
        """Vertical → horizontal → vertical; `mid` = y of the horizontal leg."""
        mid = (y1 + y2) / 2 if mid is None else mid
        sx = 1 if x2 > x1 else -1; sy = 1 if y2 > y1 else -1
        if x1 == x2: return f"M {x1},{y1} V {y2}"
        return (f"M {x1},{y1} V {mid - sy*r} Q {x1},{mid} {x1 + sx*r},{mid} H {x2 - sx*r} Q {x2},{mid} {x2},{mid + sy*r} V {y2}")

    @staticmethod
    def L_hv(x1, y1, x2, y2, r=8):
        """Single bend: horizontal then vertical."""
        sx = 1 if x2 > x1 else -1; sy = 1 if y2 > y1 else -1
        return f"M {x1},{y1} H {x2 - sx*r} Q {x2},{y1} {x2},{y1 + sy*r} V {y2}"

    @staticmethod
    def L_vh(x1, y1, x2, y2, r=8):
        """Single bend: vertical then horizontal."""
        sx = 1 if x2 > x1 else -1; sy = 1 if y2 > y1 else -1
        return f"M {x1},{y1} V {y2 - sy*r} Q {x1},{y2} {x1 + sx*r},{y2} H {x2}"

    # ---- layout check ----------------------------------------------------
    def check(self, tol: float = 2.0) -> list[str]:
        """Geometry rules a spec must satisfy (SKILL.md §6–§7). Returns human-readable issues; build.py reports them as WARN."""
        out = []; tag = f"[{self.slug}-{self.lang}]"

        def on_edge(px, py, x, y, w, h):
            inx = x - tol <= px <= x + w + tol; iny = y - tol <= py <= y + h + tol
            return (inx and (abs(py - y) <= tol or abs(py - (y + h)) <= tol)) or (iny and (abs(px - x) <= tol or abs(px - (x + w)) <= tol))

        def inside(px, py, x, y, w, h):
            return x + tol < px < x + w - tol and y + tol < py < y + h - tol

        R = self._rects; B = self._boxes
        for i, (x, y, w, h, n) in enumerate(B):
            for (x2, y2, w2, h2, n2) in B[i + 1:]:
                if x < x2 + w2 - tol and x2 < x + w - tol and y < y2 + h2 - tol and y2 < y + h - tol:
                    out.append(f"layout {tag} nodes overlap: '{n}' and '{n2}'")
            for (zx, zy, zw, zh, zn) in self._zrects:
                hit = x < zx + zw and zx < x + w and y < zy + zh and zy < y + h
                contained = x >= zx - tol and y >= zy - tol and x + w <= zx + zw + tol and y + h <= zy + zh + tol
                if hit and not contained:
                    out.append(f"layout {tag} node '{n}' straddles zone '{zn}': move it fully inside or outside")
                elif contained and y < zy + 36 - tol and x < zx + 40 + text_w(zn, self.zone_size):
                    out.append(f"layout {tag} node '{n}' covers the badge row of zone '{zn}': start nodes at y>={zy + 40:.0f}")
            if self.legend_items and y + h > self.h - 60 + tol:
                out.append(f"layout {tag} node '{n}' collides with the legend strip: keep bottom edge <= h-60 ({self.h - 60})")
        for (zx, zy, zw, zh, zn) in self._zrects:
            if self.legend_items and zy + zh > self.h - 60 + tol:
                out.append(f"layout {tag} zone '{zn}' collides with the legend strip: keep bottom edge <= h-60 ({self.h - 60})")
        def on_segment(px, py, a, b):
            (ax, ay), (bx, by) = a, b
            return (min(ax, bx) - tol <= px <= max(ax, bx) + tol) and (min(ay, by) - tol <= py <= max(ay, by) + tol) \
                   and (abs(ax - bx) <= tol or abs(ay - by) <= tol) and (abs(px - ax) <= tol if abs(ax - bx) <= tol else abs(py - ay) <= tol)

        for i, pl in enumerate(self._ends):
            if len(pl) < 2: continue
            for (px, py) in (pl[0], pl[-1]):
                ok = any(on_edge(px, py, *r[:4]) for r in R) or any(on_edge(px, py, *z[:4]) for z in self._zrects) \
                     or any(abs(px - lx) <= 8 for lx in self._lifelines) \
                     or any(on_segment(px, py, q[k], q[k + 1]) for j, q in enumerate(self._ends) if j != i for k in range(len(q) - 1))
                if ok and any(inside(px, py, *r[:4]) for r in R):
                    ok = False
                if not ok:
                    out.append(f"layout {tag} arrow endpoint ({px:.0f},{py:.0f}) touches no node, zone edge, lifeline, or other connector: compute it from the node (x+w, y+h/2 ...)")
        for (zx, zw, lx, label) in self._zlabels:
            need = lx + text_w(label, self.zone_size) * 1.1 + 8 - zx    # the title is weight 600: wider than the estimate
            if need > zw + tol:
                out.append(f"layout {tag} zone title '{label}' runs past its zone's right border: widen the zone to >= {math.ceil(need)}")
        if self.target == "video":
            vw, vh = VIDEO_FRAME
            if abs(self.w / self.h - vw / vh) > 0.01:
                out.append(f"size {tag} video canvas {self.w}x{self.h} is not 16:9: make h = w x 9/16 (e.g. 1024x576) so it fills the frame")
            px = self.name_size * vw / self.w
            if px < VIDEO_MIN_PX:
                out.append(f"size {tag} video canvas {self.w}x{self.h}: node names land at {px:.0f} px in a {vw}x{vh} frame "
                           f"(target >= {VIDEO_MIN_PX} px needs a canvas within {int(self.name_size * vw / VIDEO_MIN_PX)} wide)")
        out += self._check_flows(tag, tol)
        if self.target == "slide":
            aw, ah = SLIDE_AREA; pt = self.name_size * min(aw / self.w, ah / self.h)
            if pt < SLIDE_MIN_PT:
                side = "width" if aw / self.w <= ah / self.h else "height"
                mw, mh = int(self.name_size * aw / SLIDE_MIN_PT), int(self.name_size * ah / SLIDE_MIN_PT)
                out.append(f"size {tag} canvas {self.w}x{self.h}: on a titled 16:9 slide node names land at {pt:.1f} pt, limited by its {side} "
                           f"(target >= {SLIDE_MIN_PT} pt needs a canvas within {mw}x{mh}). Drop detail or use tile()/bare() nodes; do not shrink type")
        return out

    def _check_flows(self, tag: str, tol: float) -> list[str]:
        """Flow-mode rules: numbering, every flow drawn and numbered, badges on their own line and clear of other lines and of node text."""
        out = []
        if not self.flows and not self.steps: return out
        nums = sorted(st["n"] for st in self.steps)
        if nums and nums != list(range(1, len(nums) + 1)):
            out.append(f"flow {tag} step numbers must run 1..N without gaps or repeats, got {nums}")
        for key, (_, color, _) in self.flows.items():
            if key not in self._flow_lines: out.append(f"flow {tag} flow '{key}' has no path: draw its connectors with path(d, flow='{key}')")
            if not any(st["flow"] == key for st in self.steps): out.append(f"flow {tag} flow '{key}' has no step badge: add step(n, flow='{key}')")
            if white_contrast(color) < MIN_CONTRAST:
                out.append(f"flow {tag} flow '{key}' color {color} leaves white badge numbers at {white_contrast(color):.1f}:1 (needs >= {MIN_CONTRAST}:1): use a FLOW_COLORS name or a darker color")

        def seg_dist(px, py, a, b):
            (ax, ay), (bx, by) = a, b; dx, dy = bx - ax, by - ay
            t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
            return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

        def hits(b1, b2):
            return b1[0] < b2[0] + b2[2] - tol and b2[0] < b1[0] + b1[2] - tol and b1[1] < b2[1] + b2[3] - tol and b2[1] < b1[1] + b1[3] - tol

        for i, st in enumerate(self.steps):
            n, x, y, r, key = st["n"], st["x"], st["y"], st["r"], st["flow"]; own = self._flow_lines.get(key, [])
            straight = lambda a, b: abs(a[0] - b[0]) <= tol or abs(a[1] - b[1]) <= tol
            if own and not any(straight(a, b) and seg_dist(x, y, a, b) <= tol for pl in own for a, b in zip(pl, pl[1:])):
                out.append(f"flow {tag} step {n} at ({x:.0f},{y:.0f}) is not on a straight run of flow '{key}': put it on that flow's connector")
            reach = r + 3
            if any(seg_dist(x, y, a, b) < reach - tol for pl in self._ends if not any(pl is o for o in own) for a, b in zip(pl, pl[1:])):
                out.append(f"flow {tag} step {n} at ({x:.0f},{y:.0f}) covers another connector: slide it along its own line until it is {reach} px clear")
            badge = (x - reach, y - reach, 2 * reach, 2 * reach)
            for what, box in (("badge", badge), ("title", st["title_box"])):
                if box is None: continue
                for nb in self._boxes:
                    if hits(box, nb): out.append(f"flow {tag} {what} of step {n} overlaps node '{nb[4]}': move the badge or put the title on another side")
                for other in self.steps[i + 1:]:
                    ob = (other["x"] - other["r"] - 3, other["y"] - other["r"] - 3, 2 * other["r"] + 6, 2 * other["r"] + 6)
                    for owhat, obox in (("badge", ob), ("title", other["title_box"])):
                        if obox is not None and hits(box, obox):
                            out.append(f"flow {tag} {what} of step {n} overlaps the {owhat} of step {other['n']}: move one of them")
        if self._key_end > self.w:
            out.append(f"flow {tag} steps key ends at x={self._key_end:.0f}, past the canvas (w={self.w}): shorten titles or widen the canvas")
        return out

    # ---- render ----------------------------------------------------------
    def svg(self, frame: int | None = None) -> str:
        """The figure. frame=k (2.5.0): elements of frame k as drawn, of earlier frames faint, of later frames left out;
        elements given no frames are always drawn. None draws every element as it is."""
        if frame is not None and not 1 <= frame <= max(1, self.frame_count):
            raise ValueError(f"frame {frame} is outside 1..{self.frame_count}")
        legend = []
        if self.legend_items:
            ly = self.h - 40
            legend.append(f'<line x1="40" y1="{ly-16}" x2="{self.w-40}" y2="{ly-16}" stroke="{RULE}" stroke-width="0.8"/>')
            lx = 40
            for key, text in self.legend_items:
                if key in KIND:
                    fill, stroke, dash = KIND[key]; dsh = f' stroke-dasharray="{dash}"' if dash else ""
                    legend.append(f'<rect x="{lx}" y="{ly-8}" width="16" height="12" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1"{dsh}/>')
                elif key.startswith("arrow"):
                    dashed = key.endswith("-dashed"); st = key.split(":")[1].split("-")[0] if ":" in key else "default"
                    color, marker = ARROW[st]; dsh = ' stroke-dasharray="4,3"' if dashed else ""
                    legend.append(f'<path d="M {lx},{ly-2} H {lx+16}" stroke="{color}" stroke-width="1.2"{dsh} marker-end="url(#{marker})"/>')
                else:
                    legend.append(_icon(key, lx, ly - 12, 20, INK))
                legend.append(f'<text x="{lx+24}" y="{ly+3}" fill="{MUTED}" font-size="{LEGEND_SIZE}" font-family="{SANS}">{esc(text)}</text>')
                lx += 24 + text_w(text, LEGEND_SIZE) * 1.1 + 32
        pick = lambda items: _at_frame(items, frame)  # noqa: E731
        body = "\n".join(pick(self.zones) + pick(self.arrows) + pick(self.labels) + pick(self.nodes) + pick(self.overlay) + legend)
        hl, hw = FLOW_HEAD[self.target]
        flow_markers = "".join(f'\n    <marker id="flow-{num}" markerUnits="userSpaceOnUse" markerWidth="{hl}" markerHeight="{hw}" refX="{hl - 1}" refY="{hw / 2:g}" orient="auto"><polygon points="0 0, {hl} {hw / 2:g}, 0 {hw}" fill="{color}"/></marker>'
                               for _, color, num in self.flows.values())
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg viewBox="0 0 {self.w} {self.h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{self.slug}-title {self.slug}-desc">
  <title id="{self.slug}-title">{esc(self.title)}</title>
  <desc id="{self.slug}-desc">{esc(self.desc)}</desc>
  <defs>
    <style>
{finalize.LOCAL_FONT_FACE_CSS}
    </style>
    <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MUTED}"/></marker>
    <marker id="arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{ACCENT}"/></marker>
    <marker id="arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{LINK}"/></marker>
    <marker id="arrow-soft" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{SOFT}"/></marker>{flow_markers}
  </defs>
  <rect width="100%" height="100%" fill="{PAPER}"/>
{body}
</svg>
'''


_FRAME_GROUP = re.compile(r'<g data-frame="(\d+)-(\d+)">')


def _at_frame(items: list[str], frame: int | None) -> list[str]:
    """The elements of one paint layer as frame `frame` shows them (see Canvas.svg)."""
    if frame is None:
        return items
    out = []
    for s in items:
        m = _FRAME_GROUP.match(s)
        if m is None:
            out.append(s)
        elif frame < int(m.group(1)):
            continue
        elif frame > int(m.group(2)):
            out.append(s.replace(m.group(0), f'<g data-frame="{m.group(1)}-{m.group(2)}" opacity="{FRAME_FAINT}">', 1))
        else:
            out.append(s)
    return out


def T(lang: str, ko: str, en: str) -> str:
    """Pick a string by language so one layout renders both ko and en."""
    return ko if lang == "ko" else en


if __name__ == "__main__":  # python3 awsdiag.py → catalogue of names a spec may use
    generic_icon("user", 0, 0)
    print("node kinds :", " ".join(KIND))
    print("zone kinds :", " ".join(GROUP), "generic")
    print("arrow style:", " ".join(ARROW))
    print("node styles: node (boxed) | tile (icon above, borderless) | bare (icon left, borderless); plate=True boxes a monochrome icon (pod, server)")
    print("border weight:", " ".join(f"{k} {v} px" for k, v in BORDER.items()), "(zone borders, boxed nodes, icon plates; every zone border is solid and opaque)")
    print("targets    :", " ".join(RAMP), "(slide = larger type + a check that names land at >= 12 pt on a titled 16:9 slide;"
          " video = 16:9, names >= 28 px in a 1920x1080 frame, PNG at exactly 1920x1080)")
    print("frames     : frames=n or (first, last) on path/label/node/zone/phase; build.py --frames writes one picture a frame")
    print("flow colors:", " ".join(FLOW_COLORS), "(or #RRGGBB; check() verifies white badge numbers stay readable)")
    print("legend keys (opt-in, only when the reader asks for a key): <node kind> | arrow | arrow:<style> | arrow-dashed | arrow:<style>-dashed | <icon name>")
    print("AWS aliases:", " ".join(sorted(AWS)))
    print("generic icons:", " ".join(sorted(_generic)))
    print("any other AWS icon: file stem from assets/aws-icons/INDEX.md, e.g. Amazon-Route-53, Res_Amazon-EC2_Instance_48")
