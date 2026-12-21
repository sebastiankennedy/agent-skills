"""从角色清单生成本地配置，按文件建立软链。需要 Python 3.11+。"""

import argparse
import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
OUTPUT = AGENTS / ".generated"


def render():
    roles = tomllib.loads((AGENTS / "roles.toml").read_text())
    review = (ROOT / "instructions/code-review.md").read_text().strip()
    files = {}
    for name, role in roles.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise ValueError(f"无效角色名 {name}")
        prompt = (AGENTS / role.get("prompt", name + ".md")).read_text().strip()
        prompt = prompt.replace("{{code-review}}", review)
        if not prompt or not role["description"].strip():
            raise ValueError(f"{name} 缺少角色说明或指令")

        description = json.dumps(role["description"], ensure_ascii=False)
        header = f"---\nname: {name}\ndescription: {description}\n---\n"
        files[OUTPUT / (name + ".md")] = f"{header}\n{prompt}\n"

        fields = [f'name = "{name}"', f"description = {description}"]
        for key in ("model", "model_reasoning_effort"):
            if key in role:
                fields.append(f"{key} = {json.dumps(role[key])}")
        text = "\n".join(fields) + f"\ndeveloper_instructions = '''\n{prompt}\n'''\n"
        if tomllib.loads(text)["developer_instructions"].strip() != prompt:
            raise ValueError(f"{name} 的指令无法完整写入 TOML")
        files[OUTPUT / (name + ".toml")] = text
    return files


def plan(home, targets, files):
    links = {}
    for target in targets:
        folder, extension = {
            "codex": (".codex/agents", ".toml"),
            "claude": (".claude/agents", ".md"),
            "dsh": (".dsh/skills", ".md"),
        }[target]
        for src in files:
            if src.suffix == extension:
                links[home / folder / src.name] = src
        # Codex 和 DSH 共用 ~/.agents/skills。Cursor 可直接读取 Claude 的个人配置。
        skill_dir = ".claude/skills" if target == "claude" else ".agents/skills"
        for skill in (ROOT / "skills").glob("*/SKILL.md"):
            links[home / skill_dir / skill.parent.name] = skill.parent
    return links


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只核验配置与软链，不写入")
    parser.add_argument("targets", nargs="+", choices=["codex", "claude", "dsh"])
    args = parser.parse_args()
    files = render()
    links = plan(Path.home(), args.targets, files)
    pending = []
    for dest, src in links.items():
        if dest.is_symlink() and dest.resolve() == src.resolve():
            continue
        if dest.is_symlink() or dest.exists():
            raise SystemExit(f"同名文件或其他软链，未覆盖 {dest}")
        pending.append(dest)

    if OUTPUT.is_symlink():
        raise SystemExit(f"生成目录不能是软链 {OUTPUT}")
    changed = []
    for path, content in files.items():
        if path.is_symlink():
            raise SystemExit(f"生成文件不能是软链 {path}")
        if not path.exists() or path.read_text() != content:
            changed.append(path)

    if args.check:
        if changed or pending:
            raise SystemExit("待同步\n" + "\n".join(map(str, changed + pending)))
    else:
        OUTPUT.mkdir(exist_ok=True)
        for path in changed:
            path.write_text(files[path])
        for dest in pending:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.symlink_to(links[dest])

    print(f"角色 {len(files) // 2}，软链 {len(links)}，更新文件 {len(changed)}，新增软链 {len(pending)}")


if __name__ == "__main__":
    main()
