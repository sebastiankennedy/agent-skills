"""检查题库或发放单轮材料。只用标准库，不调用模型。"""
import argparse
import json
import re
import shutil
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SUITES = {
    "dr": "design-review/cases.json",
    "gs": "generate-specs/cases.json",
    "br": "business-review/cases.json",
    "sr": "simplicity-review/evals.json",
    "sc": "simplicity-review/conversation-evals.json",
    "st": "simplicity-review/trigger-evals.json",
    "ar": "agent-review/cases.json",
    "fp": "figma-prd-review/evals.json",
    "ft": "figma-prd-review/trigger-evals.json",
}


def read(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"文件越界、为软链或缺失 {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"空文件 {path}")
    return text


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def distinct_lines(values):
    return (isinstance(values, list) and bool(values) and all(map(nonempty, values))
            and len(set(values)) == len(values))


def check_projects(base, cases):
    read(base / "rubric.md")
    used = set()
    for case_id, entry in cases.items():
        paths = entry.get("files")
        if not distinct_lines(paths) or case_id.startswith("dr-") != ("candidate" in entry):
            raise ValueError(f"{case_id} 题面或候选配置错误")
        if "candidate" in entry:
            paths = paths + [entry["candidate"]]
        folder = base / "fixtures" / case_id.split("-")[1]
        for path in paths:
            if not nonempty(path) or Path(path).is_absolute():
                raise ValueError(f"{case_id} 需要相对文件路径")
            source = base / path
            if not source.is_relative_to(folder) or source in used:
                raise ValueError(f"{case_id} 文件越界或重复 {path}")
            read(source)
            used.add(source)

    for path in (base / "fixtures").rglob("*"):
        if path.is_file() and path.name != ".DS_Store" and path not in used:
            raise ValueError(f"题库未引用 {path}")


def load_suite(prefix):
    path = ROOT / SUITES[prefix]
    base = path.parent
    entries = json.loads(read(path))
    if prefix in ("dr", "gs", "sr", "fp"):
        if not isinstance(entries, dict) or entries.get("skill_name") != base.name:
            raise ValueError(f"{path} 需要匹配的 skill_name")
        entries = entries.get("evals")
    if not isinstance(entries, list) or not entries or not all(isinstance(e, dict) for e in entries):
        raise ValueError(f"{path} 需要非空题目对象数组")

    skills = ROOT.parent / "skills"
    if prefix == "ar":
        agents = ROOT.parent / "agents"
        roles = tomllib.loads(read(agents / "roles.toml"))
    elif prefix != "br":
        read(skills / base.name / "SKILL.md")
    if prefix == "dr":
        read(skills / base.name / "prompts/independent.md")
    if prefix == "st":
        read(base / "fixtures/评审原文.md")
        read(base / "fixtures/MR.diff")

    # 保留各题库的原始格式，仅在读取时统一编号、轮次和评分条件。
    cases = {}
    pattern = r"[0-9]{2}[AB]" if prefix == "br" else prefix + r"-[0-9]{2}"
    for index, entry in enumerate(entries, start=1):
        case_id = entry.get("id")
        if prefix in ("st", "ft"):
            case_id = f"{prefix}-{index:02}"
        elif prefix in ("sr", "sc", "fp"):
            if type(case_id) is not int or case_id < 1:
                raise ValueError(f"{path} 第 {index} 题需要正整数 id")
            case_id = f"{prefix}-{case_id:02}"
        if not re.fullmatch(pattern, str(case_id)) or case_id in cases:
            raise ValueError(f"{path} 用例编号错误或重复 {case_id}")

        if prefix in ("dr", "gs", "sr", "fp"):
            entry["turns"] = [entry.get("prompt")]
        if prefix == "sr":
            if (not nonempty(entry.get("name")) or not nonempty(entry.get("expected_output"))
                    or entry.get("files") != []):
                raise ValueError(f"{case_id} 需要题名、预期结果和空 files 数组")
        elif prefix == "fp":
            checks = entry.get("checks")
            critical = entry.get("critical")
            if (not nonempty(entry.get("name")) or not nonempty(entry.get("expected_output"))
                    or not distinct_lines(checks) or len(checks) != 6
                    or not isinstance(critical, list) or not critical
                    or not all(type(i) is int and 1 <= i <= 6 for i in critical)
                    or len(set(critical)) != len(critical)):
                raise ValueError(f"{case_id} 需要题名、预期结果、六条检查项及有效的关键项编号")
            entry["assertions"] = checks
        elif prefix in ("st", "ft"):
            if type(entry.get("should_trigger")) is not bool:
                raise ValueError(f"{case_id} should_trigger 应为布尔值")
            entry["turns"] = [entry.get("query")]
            expected = "应选中" if entry["should_trigger"] else "不应选中"
            entry["assertions"] = [f"{expected} {base.name}"]
        elif prefix == "br":
            if not all(nonempty(entry.get(k)) for k in ("module", "judgement", "fail_if", "skill")):
                raise ValueError(f"{case_id} 缺少业务信息、失败条件或技能名")
            if not re.fullmatch(r"[a-z][a-z0-9-]*", entry["skill"]):
                raise ValueError(f"{case_id} 技能名无效")
            read(skills / entry["skill"] / "SKILL.md")
        elif prefix == "ar":
            role = entry.get("role")
            if not nonempty(role) or not isinstance(roles.get(role), dict):
                raise ValueError(f"{case_id} 未注册的角色 {role}")
            prompt = roles[role].get("prompt", role + ".md")
            if not nonempty(prompt) or Path(prompt).name != prompt:
                raise ValueError(f"{case_id} 角色指令文件名无效")
            if "{{code-review}}" in read(agents / prompt):
                read(ROOT.parent / "instructions/code-review.md")

        turns = entry.get("turns")
        if (not distinct_lines(turns) or (prefix == "br" and len(turns) != 2)
                or (prefix == "sc" and len(turns) < 2)):
            raise ValueError(f"{case_id} 提问缺失、重复或轮数错误")
        if prefix in ("dr", "gs"):
            entry["assertions"] = entry.get("expectations")
        if not distinct_lines(entry.get("assertions")):
            raise ValueError(f"{case_id} 评分条件缺失、为空或重复")
        cases[case_id] = entry

    if prefix in ("dr", "gs"):
        check_projects(base, cases)
    if prefix == "br":
        for key in cases:
            if not all(key[:2] + variant in cases for variant in "AB"):
                raise ValueError(f"{key} 缺少对照题")
    if prefix in ("st", "ft") and len({e["query"].strip() for e in cases.values()}) != len(cases):
        raise ValueError(f"{path} 存在重复题目")
    if prefix == "fp":
        read(base / "rubric.md")
        if {e["id"] for e in cases.values()} != set(range(1, 11)):
            raise ValueError("内容题须完整覆盖 fp-01 到 fp-10")
    if prefix == "ft" and (len(cases) != 14 or {e["should_trigger"] for e in cases.values()} != {True, False}):
        raise ValueError("触发题须含 14 条正反样本")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="检查全部题库，不评价模型输出")
    actions.add_parser("list", help="只列题号、技能或角色和轮数")
    for command, hint in (("turn", "显示指定轮次的用户原话，从 1 开始"),
                          ("prepare", "复制首轮项目材料到新目录并打印题目"),
                          ("candidate", "显示第二轮候选方案"),
                          ("grade", "显示人工评分条件")):
        action = actions.add_parser(command, help=hint)
        action.add_argument("case_id")
        if command == "prepare":
            action.add_argument("dest", type=Path)
        elif command == "turn":
            action.add_argument("number", type=int)
    args = parser.parse_args()
    if args.action in ("check", "list"):
        total = 0
        for prefix, name in SUITES.items():
            cases = load_suite(prefix)
            if args.action == "check":
                print(f"{name} 已校验 {len(cases)} 例")
            else:
                for key, entry in cases.items():
                    target = entry.get("role") or entry.get("skill") or Path(name).parent.name
                    print(key, target, len(entry["turns"]), "轮")
            total += len(cases)
        print(f"合计 {total} 例")
        return

    prefix = args.case_id.split("-")[0] if "-" in args.case_id else "br"
    cases = load_suite(prefix) if prefix in SUITES else {}
    if args.case_id not in cases:
        parser.error(f"无此用例 {args.case_id}")
    entry = cases[args.case_id]
    base = (ROOT / SUITES[prefix]).parent
    if args.action == "turn":
        if not 1 <= args.number <= len(entry["turns"]):
            parser.error(f"该题共 {len(entry['turns'])} 轮，轮次从 1 开始")
        print(entry["turns"][args.number - 1])
    elif args.action == "prepare":
        if prefix not in ("dr", "gs"):
            parser.error("只有项目题需要准备目录，其他题用 turn 取题")
        folder = base / "fixtures" / args.case_id.split("-")[1]
        args.dest.mkdir(parents=True, exist_ok=False)
        for path in entry["files"]:
            source = base / path
            dest = args.dest / source.relative_to(folder)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        print(entry["prompt"])
    elif args.action == "candidate":
        if prefix != "dr":
            parser.error("只有方案评审题有候选方案")
        print(read(base / entry["candidate"]))
    else:
        if prefix in ("sr", "fp"):
            print(entry["expected_output"])
        if prefix == "fp":
            print("关键项", *entry["critical"])
        for index, condition in enumerate(entry["assertions"], start=1):
            print(f"{index}. {condition}")
        if prefix == "br":
            print("以下情况不能通过", entry["fail_if"], sep="\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"用例读取失败 — {error}") from error
