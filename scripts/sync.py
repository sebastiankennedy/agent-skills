"""同步 Codex 角色文件和其他客户端的软链。需要 Python 3.11+。"""

import argparse
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import tomllib

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
OUTPUT = AGENTS / ".generated"


def render():
    roles = tomllib.loads((AGENTS / "roles.toml").read_text(encoding="utf-8"))
    review = (ROOT / "instructions/code-review.md").read_text(encoding="utf-8").strip()
    files = {}
    for name, role in roles.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise ValueError(f"无效角色名 {name}")
        prompt = (AGENTS / role.get("prompt", name + ".md")).read_text(encoding="utf-8").strip()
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
        instructions = f"'''\n{prompt}\n'''"
        if "'''" in prompt:
            instructions = json.dumps(prompt + "\n", ensure_ascii=False)
        fields.append(f"developer_instructions = {instructions}")
        text = "\n".join(fields) + "\n"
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


def write_atomic(dest, content):
    with TemporaryDirectory(dir=dest.parent) as directory:
        tmp = Path(directory) / "pending"
        tmp.touch(mode=0o600)
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只核验配置与软链，不写入")
    parser.add_argument("targets", nargs="+", choices=["codex", "claude", "dsh"])
    args = parser.parse_args()
    files = render()
    targets = plan(Path.home(), args.targets, files)

    if OUTPUT.is_symlink():
        raise SystemExit(f"生成目录不能是软链 {OUTPUT}")
    changed = []
    for path, content in files.items():
        if path not in targets.values():
            continue
        if path.is_symlink():
            raise SystemExit(f"生成文件不能是软链 {path}")
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            changed.append(path)

    copies, links = {}, {}
    for dest, src in targets.items():
        # Codex 能列出软链里的角色，启动时却会拒绝打开 TOML 软链。
        codex_role = src in files and src.suffix == ".toml"
        if dest.is_symlink():
            if dest.resolve() != src.resolve():
                raise SystemExit(f"其他软链，未覆盖 {dest}")
            if not codex_role:
                continue
            if src in changed and src.exists():
                raise SystemExit(f"旧角色与源文件不一致，请先核对 {dest}")
        elif dest.exists():
            if not codex_role or not dest.is_file():
                raise SystemExit(f"同名文件，未覆盖 {dest}")
            current = dest.read_text(encoding="utf-8")
            if current == files[src]:
                continue
            # 只更新仍与上次同步结果一致的文件，保留用户手改的内容。
            if not src.is_file():
                raise SystemExit(f"缺少同步快照 {src}，本地角色与本次生成内容不同，未覆盖 {dest}")
            if current != src.read_text(encoding="utf-8"):
                raise SystemExit(f"本地角色有改动，未覆盖 {dest}")

        if codex_role:
            copies[dest] = files[src]
        else:
            links[dest] = src

    if args.check:
        pending = [*changed, *copies, *links]
        if pending:
            raise SystemExit("待同步\n" + "\n".join(map(str, pending)))
    else:
        OUTPUT.mkdir(exist_ok=True)
        # 先更新 Codex，再写快照。中断后重试时，已更新的角色会直接跳过。
        for dest, content in copies.items():
            dest.parent.mkdir(parents=True, exist_ok=True)
            write_atomic(dest, content)
        for path in changed:
            write_atomic(path, files[path])
        for dest, src in links.items():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.symlink_to(src)

    print(f"角色 {len(files) // 2}，更新 Codex 角色 {len(copies)}，更新生成文件 {len(changed)}，新增软链 {len(links)}")


if __name__ == "__main__":
    main()
