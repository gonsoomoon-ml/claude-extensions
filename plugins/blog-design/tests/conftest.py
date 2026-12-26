"""A post to test with, and how the scripts of blog-build are run. The text tests and the browser tests share it."""
import struct, subprocess, sys, zlib
from pathlib import Path
import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "blog-build" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True

POST = """---
url: https://example.org/post/
author: 홍길동
date: 2026-12-25
icon: 4
---
# 긴 제목이 있고, 쉼표에서 나뉩니다

**부제입니다**

*홍길동, 2026년 12월 25일. 개인 의견입니다.*

독자의 문제입니다. 2장에서 풉니다.

**답은 한 문장입니다.** 이어서 설명합니다.

1. **첫 번째 결정**
   설명입니다.
2. **두 번째 결정**

## 목차

## 1. 첫 장

**이 장에서 전하는 말입니다.**

근거가 있는 문장입니다([가나다](https://example.org/a)). 표 1과 그림 1을 봅니다. 사진 2장을 씁니다.

![그림이 보여 주는 것](images/one.png)

*그림 1. 설명입니다.*

| 문제 | 값 | 설명하는 장 |
|---|---:|---|
| 첫 문제 | 12 | 2장 |
| 둘째 문제 | 3 | `a \\| b` |

*표 1. 표의 설명입니다.*

## 2. 둘째 장

그림 1을 다시 봅니다. 자료가 있습니다([라마바](https://example.org/b)). 같은 자료입니다([가나다](https://example.org/a)).

- 하나
  - 안쪽
- 둘

```python
print("**그대로** 3장")
```

> 상자입니다.

### 같은 이름

### 같은 이름
"""
REFS = "https://example.org/a\t가나다\t첫 자료\t공식 문서\t2026-03-01\nhttps://example.org/b\t라마바\t둘째 [자료]\t설문 조사\t\n"


def png(path, w=64, h=36):
    path.parent.mkdir(exist_ok=True)
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"\x3b\x3a\x98" * w for _ in range(h))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b""))


def run(script, *args, cwd=None):
    r = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


@pytest.fixture
def folder(tmp_path):
    png(tmp_path / "images" / "one.png")
    (tmp_path / "post.md").write_text(POST, encoding="utf-8")
    (tmp_path / "refs.tsv").write_text(REFS, encoding="utf-8")
    code, out = run("number_refs.py", "post.md", "refs.tsv", cwd=tmp_path)
    assert code == 0, out
    return tmp_path


def page(folder, *extra):
    code, out = run("build_page.py", "post.md", *extra, cwd=folder)
    assert code == 0, out
    return (folder / "post.html").read_text(encoding="utf-8")


def change(folder, old, new):
    text = (folder / "post.md").read_text(encoding="utf-8")
    assert text.count(old) >= 1, old
    (folder / "post.md").write_text(text.replace(old, new, 1), encoding="utf-8")
