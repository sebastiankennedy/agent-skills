"""离线核对案例、图片、题库和人工评分，不调用模型，也不写文件。"""
import argparse
import hashlib
import json
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

EVALS = Path(__file__).resolve().parent
SKILL = EVALS.parents[1] / "skills" / EVALS.name
REFS = SKILL / "references"
GALLERY = REFS / "gallery.html"

sys.dont_write_bytecode = True
sys.path.insert(0, str(EVALS.parent))
from cases import load_suite, nonempty, read


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fingerprint():
    """标识离线题用到的入口与案例文字。图片由独立清单验证。"""
    digest = hashlib.sha256()
    for path in [SKILL / "SKILL.md", SKILL / "agents/openai.yaml", *sorted(REFS.glob("*.md"))]:
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


# 仅保留原始校名、简称、个人称呼和文件标识的比对摘要，避免在脚本与日志里重复原文。
PRIVATE = {
    2: {"ff94f40c52c41dc5a9723859fc2fa44f48eb7650eda99418a9a942001ab124d5",
        "b5661bec4c365b11f9790118bbabcb3164933431802e9b6ee9d38cb4c01b13f2"},
    4: {"2f7c62daf99cf4d97431abd595952c1da37d3728a2a5fc3a463bc5055afcb43d"},
    22: {"0af19a44a81dc628be8120555457ef3792a5985d3080a091d9f3e0cc1f597654"},
}


def check_privacy(path, text):
    if path.suffix == ".json":
        text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
    text = unquote(unescape(text))
    require(not re.search(r"(?:https?|file)://|figma\.com|[/\\]Users[/\\]|node-id=", text, re.I),
            f"{path.name} 含外链或私有路径")
    for length, hashes in PRIVATE.items():
        for offset in range(len(text) - length + 1):
            fragment = text[offset:offset + length]
            if hashlib.sha256(fragment.encode()).hexdigest() in hashes:
                raise ValueError(f"{path.name} 第 {text.count(chr(10), 0, offset) + 1} 行含原始标识")


def local_link(page, link):
    url = urlsplit(link)
    relative = Path(unquote(url.path))
    require(link and not (url.scheme or url.netloc or relative.is_absolute()),
            f"{page.name} 需要本地相对链接")
    target = (page.parent / relative).resolve() if url.path else page
    require((SKILL in target.parents or EVALS in target.parents) and target.is_file(),
            f"{page.name} 链接不存在或越界 — {link}")
    return target


class Gallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.anchors = set()
        self.navigation = set()
        self.in_nav = False
        self.pictures = set()
        self.section = self.href = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            require(attrs["id"] not in self.ids, "案例册锚点重复")
            self.ids.add(attrs["id"])
        if tag == "section":
            self.section = attrs["id"]
        if tag == "nav":
            self.in_nav = True
        if tag == "a":
            self.href = attrs["href"]
            local_link(GALLERY, self.href)
            if self.href.startswith("#"):
                self.anchors.add(self.href[1:])
                if self.in_nav:
                    self.navigation.add(self.href[1:])
        if tag == "img":
            src = attrs["src"]
            path = local_link(GALLERY, src)
            require(path.parent == REFS / "images" and nonempty(attrs.get("alt"))
                    and self.href == src and self.section == "case-" + path.name.split("-")[0]
                    and path.name not in self.pictures, f"检查案例分组、说明或原图链接 — {src}")
            self.pictures.add(path.name)

    def handle_endtag(self, tag):
        if tag == "a":
            self.href = None
        if tag == "section":
            self.section = None
        if tag == "nav":
            self.in_nav = False


def check_package():
    require(list(SKILL.rglob("SKILL.md")) == [SKILL / "SKILL.md"], "技能入口缺失或重复")
    read(SKILL / "README.md")
    read(SKILL / "agents/openai.yaml")
    gallery = Gallery()
    gallery.feed(read(GALLERY))
    gallery.close()
    cases = {value for value in gallery.ids if value.startswith("case-")}
    require(len(cases) == 7 and cases <= gallery.navigation and gallery.anchors <= gallery.ids,
            "案例册导航或锚点不完整")

    referenced = set()
    for root in (SKILL, EVALS):
        for path in root.rglob("*"):
            if path.suffix not in {".md", ".html", ".yaml", ".json"}:
                continue
            text = read(path)
            check_privacy(path, text)
            if path.suffix == ".md":
                for link in re.findall(r"\]\(([^)\n]+)\)", text):
                    target = local_link(path, link)
                    if target == GALLERY and "#" in link:
                        require(urlsplit(link).fragment in gallery.ids, f"{path.name} 案例锚点不存在")
                    if target.suffix == ".png":
                        referenced.add(target.name)

    pictures = {p.name: p for p in (REFS / "images").glob("*.png")}
    hashes = json.loads(read(EVALS / "images.json"))
    require(len(pictures) == 21 and isinstance(hashes, dict)
            and pictures.keys() == gallery.pictures == referenced == hashes.keys(),
            "案例笔记、案例册、图片目录与哈希清单须一致，共 21 张")
    for name, path in pictures.items():
        require(path.resolve() == path, f"图片路径不能是软链 — {name}")
        data = path.read_bytes()
        require(data.startswith(b"\x89PNG\r\n\x1a\n") and data[-8:-4] == b"IEND"
                and hashlib.sha256(data).hexdigest() == hashes[name], f"图片损坏或哈希已变 — {name}")
    print("本地材料通过，7 组案例，21 张图片，文本与链接检查无命中")


def read_scores(path, cases, candidate=None):
    rows = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(rows, list) and len(rows) == len(cases), f"{path.name} 须提交完整 10 题")
    result = {}
    for row in rows:
        require(isinstance(row, dict) and type(row.get("id")) is int, "评分行需要整数 id")
        key = f"fp-{row['id']:02}"
        require(key in cases and key not in result and row.get("mode") == "with-skill"
                and nonempty(row.get("note")), f"{key} 编号、模式或评分依据有误")
        if candidate is None:
            candidate = row.get("candidate")
            require(nonempty(candidate) and re.fullmatch("[0-9a-f]{64}", candidate), "基线缺少有效指纹")
        require(row.get("candidate") == candidate, f"{key} 版本指纹不一致")
        marks = row.get("marks")
        require(isinstance(marks, list) and len(marks) == 6
                and all(type(m) is int and m in (0, 1) for m in marks), f"{key} 需六个 0 或 1")
        require(type(row.get("veto")) is bool, f"{path.name} {key} 须填写布尔值 veto（true 或 false）")
        result[key] = row
    return result


def score(cases, path, baseline):
    current = read_scores(path, cases, fingerprint())
    previous = read_scores(baseline, cases) if baseline else {}
    total = sum(sum(row["marks"]) for row in current.values())
    failures = []
    for key, row in current.items():
        marks = row["marks"]
        critical = [i for i in cases[key]["critical"] if not marks[i - 1]]
        minimum = 6 if row["id"] in (1, 9, 10) else 5
        veto = row["veto"]
        if critical or veto or sum(marks) < minimum:
            failures.append(f"{key} {sum(marks)}/6，缺关键项 {critical}，否决 {veto}")
        if previous and sum(marks) < sum(previous[key]["marks"]):
            if nonempty(row.get("regression_reason")):
                print(key, "掉分追因", row["regression_reason"])
            else:
                failures.append(f"{key} 掉分须填写 regression_reason")
    floor = max(58, sum(sum(row["marks"]) for row in previous.values()))
    if total < floor:
        failures.append(f"总分须至少 {floor}/60")
    print(f"同版内容题 {total}/60")
    require(not failures, "、".join(failures))


def check_routing(cases, path):
    answers = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(answers, dict) and answers.keys() == cases.keys()
            and all(type(v) is bool for v in answers.values()), "路由须给出 ft-01 到 ft-14 的布尔判断")
    wrong = [key for key in cases if answers[key] != cases[key]["should_trigger"]]
    print(f"模拟路由 {len(cases) - len(wrong)}/{len(cases)}")
    require(not wrong, "路由判断有误 — " + "、".join(wrong))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fingerprint", action="store_true", help="仅输出当前文字候选版的 SHA-256")
    parser.add_argument("--scores", type=Path, help="同版 10 题评分 JSON")
    parser.add_argument("--baseline", type=Path, help="首次全量评分 JSON，与 --scores 配合")
    parser.add_argument("--routing", type=Path, help="14 条路由判断 JSON")
    args = parser.parse_args()
    if args.fingerprint:
        if args.scores or args.baseline or args.routing:
            parser.error("--fingerprint 应单独使用")
        print(fingerprint())
        return
    if args.baseline and not args.scores:
        parser.error("--baseline 需要 --scores")
    cases, routes = load_suite("fp"), load_suite("ft")
    print(f"题库通过，内容题 {len(cases)} 道，模拟路由 {len(routes)} 条")
    check_package()
    if args.scores:
        score(cases, args.scores, args.baseline)
    if args.routing:
        check_routing(routes, args.routing)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"检查未通过 — {error}") from error
