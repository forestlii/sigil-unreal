# Copyright (c) 2026 Likeon. All Rights Reserved.
"""Sigil 工作区与 Git 暂存区只读检查，供消费项目复用。"""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
try:
    import yaml
except ModuleNotFoundError:
    sys.path.append(str(ROOT / "Saved/SkillChecks/packages"))
    try:
        import yaml
    except ModuleNotFoundError:
        raise SystemExit("缺少 PyYAML，请按共用入口中的项目内依赖命令准备。")

NAMES = {"sigil-" + x for x in (
    "arsenal camera combat effects gas input interaction inventory movement "
    "narrative-authoring narrative-runtime save ui").split()}
LAYERS = (".claude", ".agents")
LINK = re.compile(r"\[[^]\n]*\]\(([^)\n]+)\)")
REFERENCE = re.compile(r"(?<![\w./])(?:(?:Public|Private|source|Source|scripts|Config|Registry|Plugins|MD)/"
                       r"[\w./+-]+\.(?:cpp|cs|h|uplugin|ini|py|ps1|json|txt|md)|Sigil\w+\.Build\.cs)\b")


def git(root, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(root), *args])


def safe(name):
    if (not name or name.startswith(("/", "\\")) or ":" in name or "\\" in name
            or ".." in name.split("/") or posixpath.normpath(name) != name):
        raise ValueError("非法项目路径 " + name)
    return name


class Tree:
    """暂存检查只读索引，不能让尚未暂存的修正掩盖待提交的错误。"""

    def __init__(self, root, staged=False):
        self.root = Path(root).resolve()
        self.index = None
        self.read_paths = set()
        self.references = {}
        if staged:
            self.index = {}
            for record in git(root, "ls-files", "-s", "-z").decode().split("\0"):
                if record:
                    fields, name = record.split("\t", 1)
                    mode, oid, stage = fields.split()
                    if stage != "0":
                        raise ValueError("索引冲突 " + name)
                    self.index[name] = (mode, oid)

    def exists(self, name):
        self.read_paths.add(safe(name))
        if self.index is not None:
            return name in self.index and self.index[name][0].startswith("100")
        path = self.root / name
        if not path.resolve().is_relative_to(self.root):
            raise ValueError("引用越界 " + name)
        return path.is_file() and not path.is_symlink()

    def read(self, name):
        if not self.exists(name):
            raise ValueError("缺文件或非常规文件 " + name)
        raw = ((self.root / name).read_bytes() if self.index is None
               else git(self.root, "cat-file", "blob", self.index[name][1]))
        return raw.decode("utf-8-sig").replace("\r\n", "\n")

    def skill_files(self, layer):
        prefix = layer + "/skills/"
        if self.index is not None:
            return {n for n in self.index if n.startswith(prefix) and n.endswith("/SKILL.md")}
        return {p.relative_to(self.root).as_posix() for p in (self.root / prefix).rglob("SKILL.md")}


def metadata(text):
    head = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", text, re.S)
    if not head:
        raise ValueError("缺少 YAML 头")
    raw = head[1]
    node = yaml.compose(raw, Loader=yaml.SafeLoader)
    if not isinstance(node, yaml.MappingNode):
        raise ValueError("YAML 必须是映射")
    keys = [key.value for key, _ in node.value]
    if any(not isinstance(k, str) for k in keys) or len(keys) != len(set(keys)):
        raise ValueError("非法或重复的 YAML 键")
    data = yaml.safe_load(raw)
    if not all(isinstance(data.get(k), str) and data[k].strip() for k in ("name", "description")):
        raise ValueError("名称或描述无效")
    return data, text[head.end():]


def destination(name, link):
    local = unquote(link.split("#", 1)[0])
    if local.startswith("/") or "\\" in local or ":" in local:
        raise ValueError("需要项目内相对链接 " + link)
    return safe(posixpath.normpath(posixpath.join(posixpath.dirname(name), local))) if local else name


def references(tree, path, text, errors):
    root = re.search(r"模块根(?:目录)?为 (source/[\w/]+/)", text)
    module = root[1] if root else None
    if "/skills/specter-" in path:
        module = "Source/ProjectSpecter/"
    if "/skills/sigil-" in path and path.startswith(".claude/") and not root:
        errors.append(path + " 缺少清晰的模块根")
    refs = tree.references.setdefault(path, set())
    for i, line in enumerate(text.splitlines(), 1):
        for url in LINK.findall(line):
            if url.startswith(("https://", "http://")):
                continue
            target = destination(path, url)
            refs.add(target)
            if not tree.exists(target):
                errors.append(f"{path}:{i} 链接失效 {target}")
            elif "#L" in url:
                mark = re.search(r"#L(\d+)(?:-L?(\d+))?$", url)
                if not mark or not (1 <= int(mark[1]) <= int(mark[2] or mark[1]) <= len(tree.read(target).splitlines())):
                    errors.append(f"{path}:{i} 行号越界 {url}")
        for match in REFERENCE.finditer(line):
            target = match[0]
            if target.startswith(("Public/", "Private/")) or "/" not in target:
                if not module:
                    errors.append(f"{path}:{i} 相对源码缺少模块根 {target}")
                    continue
                target = module + target
            refs.add(target)
            if not tree.exists(target):
                errors.append(f"{path}:{i} 请核对源码引用 {target}")


# 薄入口只允许转接说明。空行不影响判断。
NOTICE = (
    "本文件是 Codex 发现入口，共用规范在：",
    "使用本 Skill 时：",
    "1. 完整读取共用 Skill，再执行任务。",
    "2. 原文中的相对引用，以原文所在目录为基准解析；原文明示仓库根或模块根时遵从该基准。",
    "3. 更新知识时修改原文或其引用文档，不在本入口维护业务规则。",
    "4. 原文不存在、引用失效或内容冲突时明确报告，不凭空补全。",
)


def audit(tree, expected):
    errors = []
    for layer in LAYERS:
        wanted = {f"{layer}/skills/{name}/SKILL.md" for name in expected}
        for path in sorted(wanted ^ tree.skill_files(layer)):
            errors.append(path + " 缺少入口、缺少正文或模块未登记")
    for path in ("AGENTS.md", ".claude/CLAUDE.md"):
        try:
            text = tree.read(path)
            references(tree, path, text, errors)
            if path == "AGENTS.md" and ".claude/CLAUDE.md" not in text:
                errors.append(path + " 缺少共用入口")
        except ValueError as exc:
            errors.append(str(exc))
    for name in sorted(expected):
        source, entry = [f"{layer}/skills/{name}/SKILL.md" for layer in LAYERS]
        for path in (source, entry):
            try:
                text = tree.read(path)
                data, body = metadata(text)
                if data["name"] != name or not body.strip():
                    raise ValueError("目录、名称或正文无效")
                references(tree, path, text, errors)
                if path == source:
                    description = data["description"]
                    if name == "sigil-input" and re.search("Pawn 重启或 Controller 改变时执行清理再建立", body):
                        errors.append(path + " 重新核对 OnControllerChanged 与 OnPawnRestarted 的清理和重建条件")
                else:
                    if set(data) != {"name", "description"} or data["description"] != description:
                        raise ValueError("薄入口字段或触发描述与共用正文不一致")
                    links = LINK.findall(body)
                    if len(links) != 1 or destination(path, links[0]) != source:
                        raise ValueError("薄入口必须唯一指向同名共用正文")
                    lines = tuple(line.strip() for line in body.splitlines() if line.strip())
                    expected_lines = NOTICE[:1] + (f"[共用 Skill](../../../{source})",) + NOTICE[1:]
                    if lines != expected_lines:
                        raise ValueError("薄入口缺少读取要求或偏离共用模板")
            except (ValueError, yaml.YAMLError) as exc:
                errors.append(f"{path}:1 {exc}")
                break
    return errors


def staged_changes(root):
    names = git(root, "diff", "--cached", "--name-only", "--no-renames", "-z").decode().split("\0")
    index = Tree(root, True).index
    return {safe(p): index.get(p, ("delete", "")) for p in names if p}


def impacted(changes):
    affected = set()
    for path in changes:
        if path.startswith((".agents/skills/", ".claude/skills/")):
            affected.add(path.split("/")[2])
        elif path.startswith("source/"):
            name = path.split("/")[1].lower().replace("sigil", "sigil-", 1)
            if name == "sigil-narrative":
                affected.update(("sigil-narrative-runtime", "sigil-narrative-authoring"))
            else:
                affected.add(name if name in NAMES else "unmapped")
            if name in ("sigil-gas", "sigil-inventory", "sigil-combat"):
                affected.add("sigil-arsenal")
            if name == "sigil-gas":
                affected.add("sigil-combat")
        elif path in ("AGENTS.md", ".claude/CLAUDE.md") or path.startswith("scripts/skills/"):
            affected.add("workflow")
        elif not path.lower().endswith(".md"):
            affected.add("unmapped")
    return affected


def digest(changes):
    return hashlib.sha256(json.dumps(changes, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def report(errors, changes, candidates, review):
    if errors:
        for problem in sorted(set(errors)):
            print("阻断", problem)
        return 1
    for name in sorted(changes):
        if not name.startswith("@"):
            print("差异", name)
    if candidates:
        token = "Skill-Review " + digest(changes)
        print(token)
        print("需对照源码或验收证据核查", ", ".join(sorted(candidates)))
        lines = Path(review).read_text(encoding="utf-8-sig").splitlines() if review else []
        # 仅接受本次差异对应的、逐模块记录的复核依据，不允许覆盖确定错误。
        records = {}
        active = False
        for line in lines:
            if line.startswith("Skill-Review "):
                records = {}
                active = line.strip() == token
            elif line.startswith("- ") and " | " in line and active:
                name, note = line[2:].split(" | ", 1)
                if len(note.strip()) >= 8:
                    records[name] = note
        missing = candidates - records.keys()
        if missing:
            print("待复核", ", ".join(sorted(missing)), "请补入当前差异对应的逐项结论和依据")
            return 2
        print("当前差异已附逐项复核说明，内容由独立复核者判定。")
    print("确定性检查通过")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="按 Git 暂存内容核对")
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    tree = Tree(ROOT, args.staged)
    changes = staged_changes(ROOT) if args.staged else {}
    if args.staged and not changes:
        raise ValueError("没有待提交内容，日常检查请去掉 --staged")
    errors = audit(tree, NAMES)
    candidates = impacted(changes)
    if args.staged:
        changes["@base"] = git(ROOT, "rev-parse", "HEAD").decode().strip()
        if staged_changes(ROOT) != {k: v for k, v in changes.items() if k != "@base"}:
            errors.append("检查期间暂存区已变化，请重新检查")
    return report(errors, changes, candidates, args.review)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit("检查未完成 " + str(exc))
