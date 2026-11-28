"""Example spec, flow mode: an AI gateway on AWS drawn for a titled 16:9 slide.

    python3 build.py . --only gateway-flows --out /tmp/diag --png --steps

Use flow mode when requests move through the system in an order the reader should follow. It has three parts:
  1. flows       c.flow(key, title, color), one per route. Their connectors are thick and colored.
  2. steps       c.step(n, flow=key, title=True): a numbered badge on the flow's line. Numbers give the reading
                 order (1..N), the color says which flow a step belongs to, the bold title says what it does.
  3. slide type  Canvas(..., target="slide") draws names at 18 px and check() reports a canvas over 1440 x 630,
                 where names would land under 12 pt on the slide.
Borderless nodes keep the canvas inside that budget: tile() (icon above) for the main path, bare() (icon left)
for supporting services. Arrow labels are left out: the step titles and the sublabels already say it.
Every x comes from tile_w()/bare_w(), so the canvas is as narrow as the labels allow.
"""
from awsdiag import Canvas, T, RAMP, tile_w, bare_w

NS, SS = RAMP["slide"][:2]
R1, R2, YS, H = 88, 218, 344, 412        # icon tops of the two rows and of the bottom strip; canvas height
up4 = lambda v: int(-(-v // 4) * 4)


def build(lang):
    t = lambda ko, en: T(lang, ko, en)
    dev = (t("개발자", "Developer"), "Claude Code"); gw = ("Gateway", t("인증 · 한도", "auth · limits"))
    key = ("Key API", t("키 발급", "issues keys")); bed = ("Amazon Bedrock", t("모델", "models"))
    cog = ("Amazon Cognito", t("사용자 풀", "user pool")); cw = ("Amazon CloudWatch", t("로그 · 지표", "logs · metrics"))
    w = lambda n, s: tile_w(n, s, 48, NS, SS)
    # ---- x layout: developer | two descending flow lines | gateway and key API | Bedrock
    dev_cx = 24 + w(*dev) / 2; dev_r = up4(24 + w(*dev))
    v1 = dev_r + 28                       # flow 1 runs down here, outside the cloud
    cloud_x = v1 + 24
    v2 = cloud_x + 28                     # flow 2 runs down here
    w_col = max(w(*gw), w(*key)); col_cx = up4(v2 + 148 + w_col / 2)     # 148 px: room for a badge and its title
    bed_cx = up4(col_cx + w_col / 2 + 120 + w(*bed) / 2)
    cloud_r = up4(bed_cx + w(*bed) / 2 + 28); W = cloud_r + 24

    c = Canvas(W, H, "gateway-flows", t("AI 게이트웨이 요청 흐름", "AI gateway request flows"),
               t("개발자가 로그인하고 키를 받은 뒤 게이트웨이를 거쳐 Amazon Bedrock 모델을 호출하는 세 흐름",
                 "A developer signs in, gets a key, then calls Amazon Bedrock models through the gateway: three numbered flows"),
               lang, target="slide")
    c.flow("login", t("로그인", "Sign in"), "blue")
    c.flow("key", t("키 받기", "Get key"), "green")
    c.flow("call", t("모델 호출", "Call model"), "orange")
    c.zone(cloud_x, 16, cloud_r - cloud_x, H - 32, "AWS Cloud", kind="cloud")

    # nodes first: each returns the box its connectors attach to
    d = c.tile(dev_cx, R1, *dev, icon="User")
    g = c.tile(col_cx, R1, *gw, icon="EKS", focal=True)
    k = c.tile(col_cx, R2, *key, icon="Lambda")
    b = c.tile(bed_cx, R1, *bed, icon="Bedrock")
    s1 = c.bare(cloud_x + 60, YS, *cog, icon="Cognito")
    c.bare(s1.right + 40, YS, *cw, icon="CloudWatch")

    # three flows leave the developer 12 px apart; the one that turns down first leaves lowest, so none cross
    c.path(c.hline(d.right, d.top + 12, g.left), flow="call")
    c.path(c.hline(g.right, g.cy, b.left), flow="call")
    c.path(c.elbow_hvh(d.right, d.top + 24, k.left, k.cy, mid=v2), flow="key")
    c.path(c.elbow_hvh(d.right, d.top + 36, s1.left, s1.cy, mid=v1), flow="login")

    # badges sit on a straight run of their own flow, clear of other lines; titles go where nothing else is
    run = (v2 + k.left) / 2
    c.step(1, v1, R2 + 40, flow="login", title=True, side="left")
    c.step(2, run, k.cy, flow="key", title=True, side="below")
    c.step(3, run, d.top + 12, flow="call", title=True, side="above")
    return [("gateway-flows", c)]
