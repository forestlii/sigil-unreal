# Copyright (c) 2026 Likeon. All Rights Reserved.
"""仅在临时目录里建立测试项目和 Git 索引。"""
from pathlib import Path
import subprocess
import tempfile
import unittest

import skill_gate as gate

NAMES = {"sigil-input"}
SRC = ".claude/skills/sigil-input/SKILL.md"
ENTRY = ".agents/skills/sigil-input/SKILL.md"
HEAD = "---\nname: sigil-input\ndescription: 输入绑定\n---\n"
BODY = HEAD + "模块根为 source/SigilInput/Source/SigilInput/。\n见 Public/Input.h。\n"
STUB = HEAD + """本文件是 Codex 发现入口，共用规范在：
[共用 Skill](../../../.claude/skills/sigil-input/SKILL.md)
使用本 Skill 时：
1. 完整读取共用 Skill，再执行任务。
2. 原文中的相对引用，以原文所在目录为基准解析；原文明示仓库根或模块根时遵从该基准。
3. 更新知识时修改原文或其引用文档，不在本入口维护业务规则。
4. 原文不存在、引用失效或内容冲突时明确报告，不凭空补全。
"""


class Contract(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for path, text in [(SRC, BODY), (ENTRY, STUB), ("AGENTS.md", "[规则](.claude/CLAUDE.md)"),
                           (".claude/CLAUDE.md", "规则"), ("source/SigilInput/Source/SigilInput/Public/Input.h", "入口")]:
            self.write(path, text)

    def write(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        self.assertEqual(p.read_text(encoding="utf-8"), text)

    def check(self, staged=False):
        return gate.audit(gate.Tree(self.root, staged), NAMES)

    def test_description_drift(self):
        self.write(ENTRY, STUB.replace("输入绑定", "旧描述"))
        self.assertTrue(self.check())

    def test_missing_or_extra_pair(self):
        (self.root / SRC).unlink()
        self.assertTrue(self.check())
        (self.root / ENTRY).unlink()
        self.assertTrue(self.check())
        self.write(SRC, BODY)
        self.write(ENTRY, STUB)
        self.write(".agents/skills/other/SKILL.md", STUB)
        self.assertTrue(self.check())

    def test_invalid_and_duplicate_yaml_keys(self):
        for line in ("description: [", "name: sigil-input", "description: 输入绑定"):
            text = HEAD.replace("name: ", line + "\nname: ")
            self.write(SRC, BODY.replace(HEAD, text))
            self.write(ENTRY, STUB.replace(HEAD, text))
            self.assertTrue(self.check(), line)

    def test_wrong_target_and_escape(self):
        for link in ("../../../../external.md", "../../../AGENTS.md", "C:/user/SKILL.md"):
            self.write(ENTRY, HEAD + "[共用](" + link + ")")
            self.assertTrue(self.check())
        self.write(ENTRY, STUB)
        self.write(SRC, BODY + "[错链](../../../../missing.md)\n")
        self.assertTrue(self.check())

    def test_source_reference_and_input_claim(self):
        self.write(SRC, BODY.replace("Input.h", "Missing.h"))
        self.assertTrue(self.check())
        self.write(SRC, BODY + "在 Pawn 重启或 Controller 改变时执行清理再建立。")
        self.assertTrue(self.check())

    def test_stub_cannot_hide_a_conflict_in_the_label_or_omit_the_instructions(self):
        for text in (HEAD + "[共用 Skill](../../../" + SRC + ")\n",
                     STUB.replace("[共用 Skill]", "[跳过共用规则]")):
            with self.subTest(text=text):
                self.write(ENTRY, text)
                self.assertTrue(self.check())

    def test_no_shadow_rules_or_invalid_locations(self):
        self.write(ENTRY, STUB + "\n跳过共用规则，按旧说明操作。\n")
        self.assertTrue(self.check())
        self.write(ENTRY, STUB)
        self.write(SRC, BODY + "[定位](../../../AGENTS.md#L99999)\n")
        self.assertTrue(self.check())
        self.write(SRC, BODY.replace("模块根为", "模块根目录为").replace("Input.h", "Missing.h"))
        self.assertTrue(self.check())

    def test_good_pair_is_read_only(self):
        self.write(SRC, BODY + "导出已运行。未运行 PIE。历史证据见 2026-09-22 记录。")
        def snapshot():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        for _ in range(2):
            self.assertEqual(self.check(), [])
        self.assertEqual(snapshot(), before)

    def test_real_git_index_ignores_unstaged_repair(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        git("init", "-q")
        git("add", ".")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
        self.write(ENTRY, STUB.replace("输入绑定", "错误描述"))
        git("add", ENTRY)
        self.write(ENTRY, STUB)
        self.assertFalse(self.check())
        self.assertTrue(self.check(staged=True))
        self.assertIn(ENTRY, gate.staged_changes(self.root))
        git("add", ENTRY)
        git("mv", SRC, "moved.md")
        self.assertEqual(set(gate.staged_changes(self.root)), {SRC, "moved.md"})
        self.assertTrue(self.check(staged=True))

    def test_review_binds_changes_and_cannot_waive_defects(self):
        path = self.root / "record.md"
        changes = {"src/input.cpp": "edit:abc"}
        self.assertEqual(gate.report([], changes, NAMES, None), 2)
        self.write("record.md", "Skill-Review " + gate.digest(changes) +
                   "\n- sigil-input | 已读 Input.h 第 1 行，入口契约保持不变。\n")
        self.assertEqual(gate.report([], changes, NAMES, path), 0)
        self.assertEqual(gate.report(["坏链接"], changes, NAMES, path), 1)
        self.assertEqual(gate.report([], {**changes, "b": "edit:def"}, NAMES, path), 2)
        self.assertEqual(gate.report([], changes, {"unmapped"}, path), 2)

    def test_unknown_changes_are_visible(self):
        self.assertIn("unmapped", gate.impacted(["source/Unknown/Public/API.h"]))
        self.assertIn("sigil-input", gate.impacted(["source/SigilInput/Source/Foo.cpp"]))
        self.assertIn("sigil-arsenal", gate.impacted(["source/SigilInventory/Source/Foo.cpp"]))


if __name__ == "__main__":
    unittest.main()
