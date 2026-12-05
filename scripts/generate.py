#!/usr/bin/env python3
"""
Vocab Quiz Generator
从词库 JSON 生成单文件 HTML 单词测试应用。

用法:
  python3 generate.py <wordlist.json> <output.html> [--title "自定义标题"]

词库 JSON 格式见 references/wordlist-schema.md
"""
import json
import sys
import os
import re
import subprocess
import argparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
TEMPLATE_PATH = os.path.join(SKILL_DIR, "assets", "quiz-template.html")
GLOBAL_WORDS_PATH = os.path.join(SKILL_DIR, "assets", "global-words.json")
INFLECTIONS_PATH = os.path.join(SKILL_DIR, "assets", "inflections-cache.json")
EXAMPLES_PATH = os.path.join(SKILL_DIR, "assets", "examples-cache.json")
CLOZE_PATH = os.path.join(SKILL_DIR, "assets", "cloze-cache.json")


def load_global_words():
    """加载 DeepSeek 12655 词库，返回 {word_lower: {translations, phrases}}"""
    if not os.path.exists(GLOBAL_WORDS_PATH):
        return {}
    with open(GLOBAL_WORDS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    lookup = {}
    for w in data.get("words", []):
        key = w["word"].lower()
        lookup[key] = {
            "translations": w.get("translations", []),
            "phrases": w.get("phrases", [])
        }
    return lookup


def load_inflections():
    """加载单词变形缓存，返回 {word_lower: [{type, word, cn}]}"""
    if not os.path.exists(INFLECTIONS_PATH):
        return {}
    with open(INFLECTIONS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_examples():
    """加载例句缓存，返回 {word_lower: [{en, cn}]}"""
    if not os.path.exists(EXAMPLES_PATH):
        return {}
    with open(EXAMPLES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_cloze():
    """加载语法填空缓存，返回 {word_lower: {items, forms}}"""
    if not os.path.exists(CLOZE_PATH):
        return {}
    with open(CLOZE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# 不适用于中学教辅场景的搭配：性相关、毒品、酗酒、武器暴力、赌博等
_BAD_PHRASE_EN = re.compile(
    r"sexual|sex education|porn|erotic|prostitut|brothel|condom|intercourse|orgasm|masturbat|"
    r"heroin|cocaine|marijuana|cannabis|narcotic|drug abuse|"
    r"hard liquor|liquor store|alcoholic liquor|red liquor|medicinal liquor|in liquor|"
    r"screaming eagle|on the dry|offensive weapons|assault weapon|"
    r"murder|suicide|gambl|"
    r"military government|labor party|regular army|major general|air force|main force|national guard|desert storm|"
    r"cultural revolution|proletarian cultural revolution|october revolution|russian revolution|democratic revolution|social revolution", re.I)
_BAD_PHRASE_CN = re.compile(
    r"性冲动|性兴奋|性活动|性行为|性关系|性革命|性爱|性教育|娼|嫖|毒瘾|酗酒|喝醉|醉酒|烈性酒|贩酒|自杀|凶器|赌博|混蛋|他妈的|"
    r"军政府|工党|正规军|常备军|少将|空军|主力部队|国民警卫队|沙漠风暴")


def sanitize_phrases(phrases):
    """剔除全局词库中不适合中学场景的固定搭配，保留讲义自带搭配。"""
    out = []
    for ph in phrases or []:
        if not isinstance(ph, dict):
            continue
        p = str(ph.get("phrase", ""))
        t = str(ph.get("translation", ""))
        if _BAD_PHRASE_EN.search(p) or _BAD_PHRASE_CN.search(t):
            continue
        out.append(ph)
    return out


def normalize_examples(raw):
    """把字符串/对象/数组统一成 [{en, cn}]"""
    if not raw:
        return []
    if isinstance(raw, str):
        return [{"en": raw, "cn": ""}]
    if isinstance(raw, list):
        out = []
        for e in raw:
            if isinstance(e, str):
                out.append({"en": e, "cn": ""})
            elif isinstance(e, dict) and (e.get("en") or e.get("example")):
                out.append({"en": e.get("en") or e.get("example"),
                            "cn": e.get("cn") or e.get("exCn") or e.get("translation") or ""})
        return out
    if isinstance(raw, dict) and raw.get("en"):
        return [{"en": raw["en"], "cn": raw.get("cn", "")}]
    return []


def collect_word_examples(word_data):
    """从词库自身收集 ex/exCn，返回 {word_lower: [{en, cn}]}"""
    result = {}
    for theme in word_data.get("themes", []):
        for lesson in theme.get("lessons", []):
            for w in lesson.get("words", []):
                key = w["en"].lower()
                ex = normalize_examples(w.get("ex"))
                if ex:
                    excn = w.get("exCn")
                    if excn and not ex[0]["cn"]:
                        ex[0]["cn"] = excn
                    result[key] = ex
                if w.get("examples"):
                    result[key] = result.get(key, []) + normalize_examples(w.get("examples"))
    return result


def build_unit_bg_css(word_data):
    """按 lessons[].bg 生成单元背景 CSS；bg 支持 data URI 或本地图片路径（生成时内联为 base64）"""
    import base64, mimetypes
    rules, total, n = [], 0, 0
    for ti, theme in enumerate(word_data.get("themes", [])):
        for li, lesson in enumerate(theme.get("lessons", [])):
            total += 1
            bg = lesson.get("bg")
            if not bg:
                continue
            uri = bg
            if not uri.startswith("data:"):
                if not os.path.exists(uri):
                    print(f"  - 跳过背景图（文件不存在）: {theme.get('name')} / {lesson.get('name')} -> {bg}",
                          file=sys.stderr)
                    continue
                mt = mimetypes.guess_type(uri)[0] or "image/jpeg"
                with open(uri, "rb") as f:
                    uri = "data:%s;base64,%s" % (mt, base64.b64encode(f.read()).decode())
            n += 1
            rules.append('body.unit-bg.bg-%d_%d{background-image:url("%s")}' % (ti, li, uri))
            rules.append("body.unit-bg.bg-%d_%d::before{content:'';position:fixed;inset:0;z-index:0;"
                         "pointer-events:none;background:rgba(0,0,0,0.35)}" % (ti, li))
    return "\n".join(rules), n, total

def collect_all_words(word_data):
    """从词库中收集所有单词（不含短语），返回小写列表"""
    words = []
    for theme in word_data.get("themes", []):
        for lesson in theme.get("lessons", []):
            for w in lesson.get("words", []):
                words.append(w["en"].lower())
    return words


def build_deepseek_data(word_data, ds_lookup, infl_lookup, ex_lookup):
    """构建本次测试用到的 DeepSeek 数据查找表（释义+搭配+变形+例句）"""
    all_words = collect_all_words(word_data)
    word_examples = collect_word_examples(word_data)
    ds_data = {}
    for key in all_words:
        entry = {}
        if key in ds_lookup:
            entry["translations"] = ds_lookup[key]["translations"]
            entry["phrases"] = sanitize_phrases(ds_lookup[key]["phrases"])
        if key in infl_lookup:
            entry["inflections"] = infl_lookup[key]
        examples = word_examples.get(key) or normalize_examples(ex_lookup.get(key))
        if examples:
            entry["examples"] = examples
        if entry:
            ds_data[key] = entry
    return ds_data


def build_cloze_data(word_data, cloze_lookup):
    """只注入本次词库用到的语法填空数据，避免把整份缓存塞进成品。"""
    all_words = set(collect_all_words(word_data))
    return {k: v for k, v in (cloze_lookup or {}).items() if k in all_words}


def validate_js(html_content):
    """提取 <script> 内容用 node --check 验证语法"""
    s = html_content.find("<script>")
    if s == -1:
        return True, "no <script> found"
    s += 8
    e = html_content.find("</script>", s)
    if e == -1:
        return True, "no </script> found"
    js = html_content[s:e]
    tmp = "/tmp/vocab_quiz_check.js"
    with open(tmp, "w") as f:
        f.write(js)
    r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
    if r.returncode == 0:
        return True, "OK"
    return False, r.stderr[:500]


def main():
    parser = argparse.ArgumentParser(description="Generate vocab quiz HTML from wordlist JSON")
    parser.add_argument("wordlist", help="Path to wordlist JSON file")
    parser.add_argument("output", help="Output HTML file path")
    parser.add_argument("--title", help="Override app title (optional)")
    args = parser.parse_args()

    # 1. 读取词库
    if not os.path.exists(args.wordlist):
        print(f"ERROR: wordlist file not found: {args.wordlist}", file=sys.stderr)
        sys.exit(1)
    with open(args.wordlist, "r", encoding="utf-8") as f:
        word_data = json.load(f)

    # 2. 加载 DeepSeek 词库、变形缓存和例句缓存
    ds_lookup = load_global_words()
    infl_lookup = load_inflections()
    ex_lookup = load_examples()
    cloze_lookup = load_cloze()
    print(f"DeepSeek 词库: {len(ds_lookup)} 词")
    print(f"变形缓存: {len(infl_lookup)} 词")
    print(f"例句缓存: {len(ex_lookup)} 词")
    print(f"语法填空缓存: {len(cloze_lookup)} 词")

    # 3. 构建本次测试的 DeepSeek 数据
    ds_data = build_deepseek_data(word_data, ds_lookup, infl_lookup, ex_lookup)
    cloze_data = build_cloze_data(word_data, cloze_lookup)
    all_words = collect_all_words(word_data)
    matched = sum(1 for w in all_words if w in ds_lookup)
    with_infl = sum(1 for w in all_words if w in infl_lookup)
    with_ex = sum(1 for w in all_words if w in ds_data and ds_data[w].get("examples"))
    print(f"本次词库: {len(all_words)} 词")
    print(f"  - 匹配 DeepSeek 释义: {matched}/{len(all_words)}")
    print(f"  - 有变形数据: {with_infl}/{len(all_words)}")
    print(f"  - 有例句: {with_ex}/{len(all_words)}")
    print(f"  - 有语法填空: {len(cloze_data)}/{len(all_words)}")

    # 4. 读取模板并注入
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    word_js = "const WORD_DATA = " + json.dumps(word_data, ensure_ascii=False, indent=2) + ";"
    ds_js = "const DEEPSEEK_DATA = " + json.dumps(ds_data, ensure_ascii=False, indent=2) + ";"
    cloze_js = "const CLOZE_DATA = " + json.dumps(cloze_data, ensure_ascii=False, indent=2) + ";"

    bg_css, bg_n, bg_total = build_unit_bg_css(word_data)
    print(f"  - 单元背景图: {bg_n}/{bg_total}")
    output = template.replace("/*WORD_DATA_PLACEHOLDER*/", word_js)
    output = output.replace("/*DEEPSEEK_DATA_PLACEHOLDER*/", ds_js)
    output = output.replace("/*CLOZE_DATA_PLACEHOLDER*/", cloze_js)
    output = output.replace("/*UNIT_BG_PLACEHOLDER*/", bg_css)

    # 5. 可选：覆盖标题（模板中首页标题为 <h1 ...>Vocab Quiz</h1>）
    if args.title:
        import re as _re
        output = _re.sub(r'(<h1[^>]*>)Vocab Quiz(</h1>)',
                         lambda m: m.group(1) + args.title + m.group(2),
                         output, count=1)
        output = output.replace("<title>Vocab Quiz</title>",
                                "<title>%s</title>" % args.title, 1)

    # 6. 语法验证
    ok, msg = validate_js(output)
    if not ok:
        print(f"ERROR: JS syntax check failed:\n{msg}", file=sys.stderr)
        sys.exit(1)
    print(f"JS 语法验证: {msg}")

    # 7. 写入输出
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(output)

    size_kb = len(output) / 1024
    print(f"\n✅ 生成成功: {args.output} ({size_kb:.1f} KB)")
    print(f"   双击在浏览器中打开即可使用")


if __name__ == "__main__":
    main()
