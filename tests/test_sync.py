from contextlib import redirect_stdout
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch


CLIENTS = ("codex", "claude", "dsh")


class SyncTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / "home"
        self.script = self.root / "scripts/sync.py"
        self.prompt = self.root / "agents/demo.md"
        self.snapshot = self.root / "agents/.generated/demo.toml"
        self.role = self.home / ".codex/agents/demo.toml"
        for folder in ("scripts", "agents", "instructions", "skills/sample"):
            (self.root / folder).mkdir(parents=True)
        source = Path(__file__).resolve().parents[1] / "scripts/sync.py"
        self.script.write_bytes(source.read_bytes())
        (self.root / "agents/roles.toml").write_text('[demo]\ndescription = "示例"', encoding="utf-8")
        (self.root / "instructions/code-review.md").write_text("评审", encoding="utf-8")
        (self.root / "skills/sample/SKILL.md").touch()
        self.prompt.write_text("请{{code-review}}", encoding="utf-8")

    def sync(self, *args):
        with (
            patch.dict(os.environ, HOME=str(self.home)),
            patch.object(sys, "argv", [str(self.script), *args]),
            redirect_stdout(None),
        ):
            runpy.run_path(str(self.script), run_name="__main__")

    def state(self):
        return {p: (p.lstat().st_ino, p.lstat().st_mtime_ns) for p in self.root.rglob("*")}

    def assert_stops_before_writing(self, message, *args):
        before = self.state()
        with self.assertRaisesRegex(SystemExit, message):
            self.sync(*args)
        self.assertEqual(before, self.state())

    def test_install_and_repeat(self):
        self.assert_stops_before_writing("待同步", "--check", *CLIENTS)
        self.sync(*CLIENTS)
        self.assertFalse(self.role.is_symlink())
        self.assertEqual(self.role.stat().st_mode & 0o077, 0)
        self.assertEqual(self.role.read_bytes(), self.snapshot.read_bytes())
        self.assertIn("请评审", self.role.read_text(encoding="utf-8"))
        before = self.state()
        self.sync("--check", *CLIENTS)
        self.sync(*CLIENTS)
        self.assertEqual(before, self.state())

    def legacy_install(self):
        self.sync(*CLIENTS)
        self.role.unlink()
        self.role.symlink_to(self.snapshot)

    def test_migrate_only_codex_role(self):
        self.legacy_install()
        self.assert_stops_before_writing("demo.toml", "--check", *CLIENTS)
        links = {
            p: p.lstat().st_ino for p in self.home.rglob("*")
            if p.is_symlink() and p != self.role
        }
        self.assertEqual(len(links), 4)
        self.sync("codex")
        self.assertFalse(self.role.is_symlink())
        self.assertEqual(self.role.read_bytes(), self.snapshot.read_bytes())
        for path, inode in links.items():
            self.assertEqual(path.lstat().st_ino, inode)
        self.sync("--check", *CLIENTS)

    def test_foreign_link_or_directory(self):
        self.role.parent.mkdir(parents=True)
        self.role.symlink_to(self.home / "other.toml")
        self.assert_stops_before_writing("其他软链", *CLIENTS)
        self.role.unlink()
        self.role.mkdir()
        self.assert_stops_before_writing("同名文件", *CLIENTS)

    def test_edited_role(self):
        self.sync("codex")
        self.role.write_text("本地修改", encoding="utf-8")
        self.assert_stops_before_writing("本地角色有改动", *CLIENTS)

    def test_edit_through_legacy_link(self):
        self.legacy_install()
        self.role.write_text("本地修改", encoding="utf-8")
        self.assert_stops_before_writing("旧角色", *CLIENTS)

    def test_independent_updates(self):
        self.sync(*CLIENTS)
        original = self.role.read_bytes()
        prompt = """请检查 '''引号''' 和 "反斜杠" \\ 示例"""
        self.prompt.write_text(prompt, encoding="utf-8")
        self.sync("claude", "dsh")
        self.assertEqual(self.role.read_bytes(), original)
        self.assertEqual(self.snapshot.read_bytes(), original)
        self.assert_stops_before_writing("待同步", "--check", "codex")
        self.sync("codex")
        config = tomllib.loads(self.role.read_text(encoding="utf-8"))
        self.assertEqual(config["developer_instructions"], prompt + "\n")
        self.sync("--check", *CLIENTS)
        self.prompt.write_text("第三版", encoding="utf-8")
        self.sync("codex")
        self.assert_stops_before_writing("待同步", "--check", "claude", "dsh")

    def test_missing_snapshot(self):
        self.sync("codex")
        original = self.role.read_bytes()
        self.snapshot.unlink()
        self.sync("codex")
        self.assertEqual(self.snapshot.read_bytes(), original)
        self.snapshot.unlink()
        self.prompt.write_text("新版", encoding="utf-8")
        self.assert_stops_before_writing("缺少.*快照", "codex")

    def test_retry_after_snapshot_failure(self):
        self.sync("codex")
        original = self.snapshot.read_bytes()
        self.prompt.write_text("新版", encoding="utf-8")
        replace = Path.replace

        def fail_snapshot(path, dest):
            if dest == self.snapshot:
                raise OSError("写入中断")
            return replace(path, dest)

        with patch.object(Path, "replace", fail_snapshot), self.assertRaisesRegex(OSError, "写入中断"):
            self.sync("codex")
        self.assertNotEqual(self.role.read_bytes(), original)
        self.assertEqual(self.snapshot.read_bytes(), original)
        self.assertEqual(list(self.snapshot.parent.iterdir()), [self.snapshot])
        self.sync("codex")
        self.assertEqual(self.snapshot.read_bytes(), self.role.read_bytes())
