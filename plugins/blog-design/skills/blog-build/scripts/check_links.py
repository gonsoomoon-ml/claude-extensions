#!/usr/bin/env python3
"""Open every outside link of a post or page once and say which ones do not answer.

usage: python3 check_links.py post.md [more files ...]

ok = answered. look = the site refuses automatic visits (401, 403, 429, ...): open it by hand, and do not run this again on it.
dead = no such page, or no answer. Exit 1 when a link is dead. Eight at a time, one visit a link.
"""
import re, sys, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from build_page import ADDRESS, only_text

AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


def as_sent(url):
    """the address as a browser sends it: letters such as 가 or é in the signs that the web understands"""
    p = urllib.parse.urlsplit(url)
    host = p.netloc if p.netloc.isascii() else p.netloc.encode("idna").decode()
    coded = lambda s: urllib.parse.quote(s, safe="%/:@!$&'()*+,;=~?[]")
    return urllib.parse.urlunsplit((p.scheme, host, coded(p.path), coded(p.query), ""))


def visit(url):
    try:
        ask = urllib.request.Request(as_sent(url), headers={"User-Agent": AGENT, "Accept": "text/html,*/*", "Accept-Language": "ko,en;q=0.8"})
        with urllib.request.urlopen(ask, timeout=25) as r:
            return "ok", r.status, url
    except urllib.error.HTTPError as e:
        return ("dead" if e.code in (404, 410) or e.code >= 500 else "look"), e.code, url
    except Exception as e:
        return "dead", type(e).__name__, url


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    urls = []
    for path in sys.argv[1:]:
        text = open(path, encoding="utf-8").read()
        if path.endswith(".md"):      # what stands in code or in a note to oneself is no link
            text = "\n".join(only_text(text.split("\n"), 1))
        for u in re.findall(r"\]\((https?://" + ADDRESS + r")\)", text) + [unescape(x) for x in re.findall(r'href="(https?://[^"]+)"', text)]:
            if u not in urls:
                urls.append(u)
    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(visit, urls))
    for state, code, url in found:
        if state != "ok":
            print(f"{state:4}  {code}  {url}")
    count = lambda s: sum(f[0] == s for f in found)
    print(f"{len(found)} links: {count('ok')} ok, {count('look')} to open by hand, {count('dead')} dead")
    sys.exit(1 if count("dead") else 0)


if __name__ == "__main__":
    main()
