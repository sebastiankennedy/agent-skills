"""Check the case library or hand out one stage. No model or network required."""
import argparse
import json
import re
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SUITES = {"dr": "design-review", "gs": "generate-specs"}


def distinct_lines(values):
    return (isinstance(values, list) and bool(values)
            and all(isinstance(v, str) and v.strip() for v in values)
            and len(set(values)) == len(values))


def load_suite(prefix):
    name = SUITES[prefix]
    base = ROOT / name
    manifest = json.loads((base / "cases.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"{name} 题库应为 JSON 对象")
    entries = manifest.get("evals")
    if manifest.get("skill_name") != name or not isinstance(entries, list) or not entries:
        raise ValueError(f"{name} 需要匹配的 skill_name 和非空 evals 数组")
    for doc in (base / "rubric.md", ROOT.parent / "skills" / name / "SKILL.md"):
        if not doc.read_text(encoding="utf-8").strip():
            raise ValueError(f"{doc} 为空")

    cases = {}
    used = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"{name} 的每道题应为 JSON 对象")
        case_id = entry.get("id")
        if not re.fullmatch(prefix + r"-[0-9]{2}", str(case_id)) or case_id in cases:
            raise ValueError(f"{name} 用例编号错误或重复 {case_id}")
        if not isinstance(entry.get("prompt"), str) or not entry["prompt"].strip():
            raise ValueError(f"{case_id} 缺少提问")
        if not distinct_lines(entry.get("expectations")):
            raise ValueError(f"{case_id} 评分条件缺失、为空或重复")
        paths = entry.get("files")
        if not distinct_lines(paths) or (prefix == "dr") != ("candidate" in entry):
            raise ValueError(f"{case_id} 题面或候选配置错误")
        if prefix == "dr":
            paths = paths + [entry["candidate"]]
        folder = base / "fixtures" / case_id.split("-")[1]
        for path in paths:
            if not isinstance(path, str) or Path(path).is_absolute():
                raise ValueError(f"{case_id} 需要相对文件路径")
            source = base / path
            if (source.resolve() != source or not source.is_relative_to(folder)
                    or source in used or not source.is_file()):
                raise ValueError(f"{case_id} 文件越界、重复或缺失 {path}")
            if not source.read_text(encoding="utf-8").strip():
                raise ValueError(f"{case_id} 空文件 {path}")
            used.add(source)
        cases[case_id] = entry, folder

    for path in (base / "fixtures").rglob("*"):
        if path.is_file() and path.name != ".DS_Store" and path not in used:
            raise ValueError(f"题库未引用 {path}")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="检查两套题库，不评价模型输出")
    for command, hint in (("prepare", "复制首轮材料到新目录并打印题目"),
                          ("candidate", "显示第二轮候选方案"),
                          ("grade", "显示人工评分条件")):
        action = actions.add_parser(command, help=hint)
        action.add_argument("case_id")
        if command == "prepare":
            action.add_argument("dest", type=Path)
    args = parser.parse_args()
    if args.action == "check":
        for prefix, name in SUITES.items():
            print(f"{name} 已校验 {len(load_suite(prefix))} 例")
        return

    prefix = args.case_id.split("-")[0]
    cases = load_suite(prefix) if prefix in SUITES else {}
    if args.case_id not in cases:
        parser.error(f"无此用例 {args.case_id}")
    entry, folder = cases[args.case_id]
    base = ROOT / SUITES[prefix]
    if args.action == "prepare":
        args.dest.mkdir(parents=True, exist_ok=False)
        for path in entry["files"]:
            source = base / path
            dest = args.dest / source.relative_to(folder)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        print(entry["prompt"])
    elif args.action == "candidate":
        if "candidate" not in entry:
            parser.error("这套用例由规格编写者自行区分需求和候选，无第二份输入")
        print((base / entry["candidate"]).read_text(encoding="utf-8"))
    else:
        for index, condition in enumerate(entry["expectations"], start=1):
            print(f"{index}. {condition}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"用例读取失败 — {error}") from error
