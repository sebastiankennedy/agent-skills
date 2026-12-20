"""Print one turn or its rubric. Keep all other prompts private."""
import argparse
import json
from pathlib import Path


def main():
    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=[case["id"] for case in cases])
    parser.add_argument("stage", choices=["1", "2", "grade"])
    args = parser.parse_args()
    case = next(item for item in cases if item["id"] == args.case)
    if args.stage == "grade":
        print(*case["assertions"], "以下情况不能通过", case["fail_if"], sep="\n")
    else:
        print(case["turns"][int(args.stage) - 1])


if __name__ == "__main__":
    main()
