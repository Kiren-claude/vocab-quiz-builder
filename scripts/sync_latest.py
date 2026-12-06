#!/usr/bin/env python3
"""Rebuild the quiz template from the published AI word-test app."""
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://4mfh55wbxs1ku.doubao.link/app/app_17ke6e0e7yt"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "quiz-template.html"
NAMES = ("WORD_DATA", "DEEPSEEK_DATA", "CLOZE_DATA")


def strip_const(text: str, name: str) -> str:
    marker = f"const {name} = "
    start = text.find(marker)
    if start < 0:
        raise SystemExit(f"missing {name}")
    i = start + len(marker)
    while i < len(text) and text[i] not in "{[":
        i += 1
    if i >= len(text):
        raise SystemExit(f"no value for {name}")
    depth = 0
    quote = ""
    esc = False
    j = i
    while j < len(text):
        ch = text[j]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = ""
        else:
            if ch in "\"'`":
                quote = ch
            elif ch in "{[":
                depth += 1
            elif ch in "}]":
                depth -= 1
                if depth == 0:
                    k = j + 1
                    while k < len(text) and text[k] in " \t\r\n":
                        k += 1
                    if k >= len(text) or text[k] != ";":
                        raise SystemExit(f"expected ; after {name} at {k}")
                    return text[:start] + f"/*{name}_PLACEHOLDER*/" + text[k + 1:]
        j += 1
    raise SystemExit(f"unterminated {name}")


html = urlopen(Request(URL, headers={"User-Agent": "vocab-quiz-builder-sync/1.0"}), timeout=180).read().decode("utf-8")
for n in NAMES:
    html = strip_const(html, n)
if "/*WORD_DATA_PLACEHOLDER*/" not in html or "/*CLOZE_DATA_PLACEHOLDER*/" not in html:
    raise SystemExit("placeholder check failed")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
