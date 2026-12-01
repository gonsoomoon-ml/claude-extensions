"""Example: a sequence diagram for a narrated video, built up one request at a time (2.5.0).

    python3 build.py . --only frames-example --langs en --frames --png

writes frames-example-en.svg (every request) and frames-example-f1-en.svg ... f5 (one more request each, the current one
as drawn, the earlier ones faint), each PNG at exactly 1920 x 1080 (target="video"). A reel shows the frames in order,
one sentence each; demo-video's "steps" segment pairs them and dissolves each into the next.
"""
from awsdiag import Canvas, T

H = 56
ROWS = [  # (phase, request, response, accent response)
    (1, "① POST /login", "a session token", False),
    (1, "② GET /profile", "name and address", False),
    (2, "③ POST /cart", "the cart", False),
    (2, "④ POST /checkout", "the order id", True),
    (2, "⑤ GET /orders/{id}", "the order status", False),
]


def build(lang):
    t = lambda ko, en: T(lang, ko, en)  # noqa: E731
    W, Hc, STEP, box_w = 1024, 576, 38, 230
    ax, sx = 20 + box_w // 2, W - 20 - box_w // 2
    mid = (ax + sx) // 2
    y0 = 16 + H
    c = Canvas(W, Hc, "frames-example", t("요청 순서", "Request order"),
               t("로그인할 때 두 요청, 주문할 때 세 요청", "Two requests to sign in, three to place an order"), lang, target="video")
    b1 = y0 + 14
    r1 = b1 + 40
    b2 = r1 + STEP * 3 + 36
    r2 = b2 + 40
    y_end = r2 + STEP * 5 + 24
    c.phase(12, b1, W - 24, r1 + STEP * 3 + 18 - b1, t("로그인", "Sign in"), frames=(1, 2))
    c.phase(12, b2, W - 24, y_end - 6 - b2, t("주문", "Order"), frames=(3, 5))
    c.lifeline(ax, y0, y_end)
    c.lifeline(sx, y0, y_end)
    y = r1
    for k, (phase, call, ret, accent) in enumerate(ROWS, start=1):
        if phase == 2 and y < r2:
            y = r2
        c.path(c.hline(ax, y, sx), style="link", frames=k)
        c.label(mid, y - 10, call, size=16, color="#232F3E", frames=k)
        c.path(c.hline(sx, y + STEP, ax), style="accent" if accent else "default", dashed=True, frames=k)
        c.label(mid, y + STEP - 10, ret, size=16, color="#232F3E", frames=k)
        y += 2 * STEP
    c.node(ax - box_w // 2, 16, box_w, H, "Client", t("브라우저", "the browser"), icon="laptop", kind="input")
    c.node(sx - box_w // 2, 16, box_w, H, t("웹 API", "Web API"), t("주문 서비스", "orders service"), icon="server", kind="focal")
    return [("frames-example", c)]
