#!/usr/bin/env python3
"""Validate a repo-onboarding-map Markdown file against facts.json.

Usage:
    python3 validate_repo_map.py <map.md> --facts <slug>.facts.json

Hard gates:
  1. header contains repo URL, commit (12 hex), date, license, primary language;
  2. seven sections complete, in order, non-empty, within length limits;
  3. every backticked repo path exists in facts;
  4. every command in "运行与测试" is traceable to facts.commands;
  5. "最近热点" rows match facts.hot_files paths and change counts;
  6. "新手首个 PR 路线" has 3-5 steps and cites real TODO (path:line) or real docs/tests;
  7. "维护者注记" carries at least one fact-checkable number or path and no vague filler;
  8. facts.json is a well-formed delivered artifact, sitting next to the map.

facts.json is a deliverable, not just validator input. This Skill produces no images,
so the validator accepts no image arguments.
Standard library only. Exit 0 = pass, 1 = fail.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SECTIONS = ["一句话", "模块地图", "运行与测试", "入口与数据流", "最近热点", "新手首个 PR 路线", "维护者注记"]
LIMITS = {"一句话": 80, "入口与数据流": 500, "新手首个 PR 路线": 600, "维护者注记": 500}
BANNED = ["建议进一步完善", "持续优化", "加强社区运营", "可以进一步研究", "值得期待", "未来可期"]
PLACEHOLDERS = ["REPLACE_WITH", "{{", "}}"]
PATH_EXT = re.compile(r"\.(py|js|mjs|cjs|ts|tsx|jsx|md|json|toml|ya?ml|sh|css|html|go|rs|txt|cfg|ini|lock)$", re.I)
BACKTICK_RE = re.compile(r"`([^`\n]+)`")


def parse_map(md: str) -> tuple[str, dict[str, str], list[str]]:
    header_lines: list[str] = []
    sections: dict[str, str] = {}
    order: list[str] = []
    current: str | None = None
    buf: list[str] = []
    for ln in md.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", ln)
        if m:
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            title = re.sub(r"^[0-9]+[.、)）]?\s*", "", m.group(1)).strip().rstrip("：:")
            current = title
            order.append(title)
            buf = []
        elif current is None:
            header_lines.append(ln)
        else:
            buf.append(ln)
    if current is not None:
        sections[current] = "\n".join(buf).strip()
    return "\n".join(header_lines), sections, order


def char_count(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def normalize_cmd(line: str) -> str:
    line = re.sub(r"^\$\s+", "", line.strip())
    return re.sub(r"\s+", " ", line)


def command_matches(line: str, facts_commands: list[str]) -> bool:
    line = normalize_cmd(line)
    for cmd in facts_commands:
        cmd = normalize_cmd(cmd)
        if line == cmd or line.startswith(cmd + " "):
            return True
    return False


def is_path_like(token: str) -> bool:
    if not token or token.startswith(("http://", "https://", "$", "-", "@")):
        return False
    if any(ch in token for ch in "*<>|=()[]{},;") or " " in token:
        return False
    if token in ("TODO", "FIXME", "PASS", "README"):
        return False
    if "/" in token:
        return True
    return bool(PATH_EXT.search(token))

def path_exists(token: str, facts: dict) -> bool:
    tok = token.strip()
    if tok.startswith("./"):
        tok = tok[2:]
    tok = tok.rstrip("/")
    if not tok:
        return False
    paths = facts.get("paths", [])
    path_set = facts.get("_path_set")
    if path_set is None:
        path_set = set(paths)
        facts["_path_set"] = path_set
    if tok in path_set:
        return True
    if any(p.startswith(tok + "/") for p in paths):
        return True
    if "/" not in tok:
        return any(p == tok or p.endswith("/" + tok) for p in paths)
    return False


def check_backtick_paths(section: str, sec_name: str, facts: dict, errs: list[str]) -> list[str]:
    found: list[str] = []
    for tok in BACKTICK_RE.findall(section):
        tok = tok.strip()
        if not is_path_like(tok):
            continue
        found.append(tok)
        # Bare filenames may legitimately name generated outputs or missing files
        # (e.g. facts.json, CONTRIBUTING.md); only repo-relative paths are hard-checked here.
        path_tok = re.sub(r":\d+$", "", tok)
        if "/" in path_tok and not path_exists(path_tok, facts):
            errs.append(f"{sec_name}：路径在仓库中不存在：`{tok}`")
    return found


def parse_table_rows(body: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for ln in body.splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c or "") for c in cells):
            continue
        rows.append(cells)
    return rows


FACTS_KEYS = (
    "schema", "generated_at", "repo", "commands", "entry_points", "tests",
    "ci", "docs", "hot_files", "window_days", "window_commits",
    "todos", "todo_count", "paths", "files",
)
REPO_KEYS = ("name", "remote_url", "commit", "short_commit", "license",
             "primary_language", "file_count", "top_level")


def check_facts_package(facts: dict, facts_path: Path, map_path: Path) -> list[str]:
    """facts.json 是正式交付物：结构完整、可二次消费，且与地图同目录。"""
    errs: list[str] = []
    if facts.get("schema") != "repo-onboarding-map/v1":
        errs.append(f"facts.json schema 不是 repo-onboarding-map/v1：{facts.get('schema')!r}")
    for key in FACTS_KEYS:
        if key not in facts:
            errs.append(f"facts.json 作为交付物缺少字段：{key}")
    repo = facts.get("repo", {})
    for key in REPO_KEYS:
        if not repo.get(key):
            errs.append(f"facts.json repo 缺少字段：{key}")
    for key in ("commands", "entry_points", "paths", "files"):
        if not isinstance(facts.get(key), list):
            errs.append(f"facts.json 字段应为数组：{key}")
    if not facts.get("generated_at"):
        errs.append("facts.json 缺少生成日期")
    if facts_path.parent.resolve() != map_path.parent.resolve():
        errs.append("facts.json 必须与地图交付在同一目录（它是正式交付物）")
    return errs



def check_numeric_claims(md: str, facts: dict, errs: list[str]) -> None:
    """Validate explicit count claims against facts, so stale/inflated numbers fail."""
    repo = facts.get("repo", {})
    tests = facts.get("tests", {})
    checks = [
        (r"共\s*(\d+)\s*个文件", repo.get("file_count"), "文件总数"),
        (r"(?:测试文件|测试)\s*(?:共|为|有)?\s*(\d+)\s*个", tests.get("count"), "测试文件数"),
        (r"(\d+)\s*个\s*(?:测试文件|测试)", tests.get("count"), "测试文件数"),
        (r"CI\s*(?:工作流|配置)?\s*(?:共|为|有)?\s*(\d+)\s*个", len(facts.get("ci", [])), "CI 配置数"),
        (r"(\d+)\s*个\s*CI", len(facts.get("ci", [])), "CI 配置数"),
        (r"TODO(?:/FIXME)?\s*(?:为|共|有)?\s*(\d+)\s*个", facts.get("todo_count"), "TODO 数"),
        (r"(\d+)\s*个\s*TODO", facts.get("todo_count"), "TODO 数"),
        (r"(\d+)\s*次提交", facts.get("window_commits"), "提交次数"),
    ]
    for pattern, expected, label in checks:
        if expected is None:
            continue
        for m in re.finditer(pattern, md):
            try:
                got = int(m.group(1))
            except (TypeError, ValueError):
                continue
            if got != int(expected):
                errs.append(f"数字声明与 facts 不一致：{label} 写为 {got}，事实是 {expected}（{m.group(0)}）")
                break


def validate(map_path: Path, facts: dict, facts_path: Path) -> list[str]:
    errs: list[str] = []
    md = map_path.read_text(encoding="utf-8")
    header, sections, order = parse_map(md)

    for ph in PLACEHOLDERS:
        if ph in md:
            errs.append(f"文中残留占位符：{ph}")

    repo = facts.get("repo", {})
    short_commit = repo.get("short_commit") or (repo.get("commit") or "")[:12]
    if not re.search(r"(https?://|git@)", header):
        errs.append("卡头缺少仓库链接")
    if short_commit and short_commit not in header:
        errs.append(f"卡头缺少 commit 前 12 位：{short_commit}")
    if not re.search(r"(19|20)\d{2}-\d{2}-\d{2}", header):
        errs.append("卡头缺少生成日期（YYYY-MM-DD）")
    if "license" not in header.lower():
        errs.append("卡头缺少 License")
    if "主语言" not in header:
        errs.append("卡头缺少主语言")

    missing = [s for s in SECTIONS if s not in sections]
    if missing:
        errs.append("缺少栏目：" + "、".join(missing))
    extra = [s for s in order if s not in SECTIONS]
    if extra:
        errs.append("出现非约定栏目：" + "、".join(extra))
    present = [s for s in order if s in SECTIONS]
    if present != [s for s in SECTIONS if s in sections]:
        errs.append("栏目顺序与约定不一致：" + " → ".join(present))

    for s in SECTIONS:
        body = sections.get(s, "")
        if not body:
            errs.append(f"栏目为空：{s}")
            continue
        if s in LIMITS and char_count(body) > LIMITS[s]:
            errs.append(f"{s} 超字数上限：{char_count(body)} > {LIMITS[s]}")

    check_numeric_claims(md, facts, errs)

    if "一句话" in sections:
        one = sections["一句话"]
        if len(re.findall(r"[\u4e00-\u9fff]", one)) < 8:
            errs.append("一句话信息量不足（中文少于 8 字）")

    # 模块地图
    if "模块地图" in sections:
        body = sections["模块地图"]
        check_backtick_paths(body, "模块地图", facts, errs)
        rows = parse_table_rows(body)
        if len(rows) < 3:
            errs.append("模块地图需要 Markdown 表格，含表头且至少 2 个模块行")
        else:
            hdr = " ".join(rows[0])
            if not ("路径" in hdr and "职责" in hdr):
                errs.append("模块地图表头必须包含「路径」「职责」")
            for row in rows[1:]:
                if not row or not row[0]:
                    continue
                cell = row[0].strip("` ")
                if not path_exists(cell, facts):
                    errs.append(f"模块地图：路径不存在：`{cell}`")

    # 运行与测试
    if "运行与测试" in sections:
        body = sections["运行与测试"]
        blocks = re.findall(r"```[A-Za-z0-9_-]*\n(.*?)```", body, flags=re.S)
        if not blocks:
            errs.append("运行与测试：需要一个 ``` 命令代码块")
        else:
            cmd_lines = []
            for block in blocks:
                for raw in block.splitlines():
                    line = raw.strip()
                    if not line or line.startswith("#") or line.startswith("//"):
                        continue
                    cmd_lines.append(line)
                    if not command_matches(line, facts.get("commands", [])):
                        errs.append(f"运行与测试：命令无法在 facts.commands 中回查：`{line}`")
            if not cmd_lines:
                errs.append("运行与测试：命令代码块为空")

    # 入口与数据流
    if "入口与数据流" in sections:
        body = sections["入口与数据流"]
        check_backtick_paths(body, "入口与数据流", facts, errs)
        entries = facts.get("entry_points", [])
        if entries and not any(e in body for e in entries):
            errs.append("入口与数据流：未提到 facts.entry_points 中的任何入口文件：" + "、".join(entries[:5]))

    # 最近热点
    if "最近热点" in sections:
        body = sections["最近热点"]
        check_backtick_paths(body, "最近热点", facts, errs)
        window = facts.get("window_days")
        if window is not None and str(window) not in body:
            errs.append(f"最近热点：未写明统计窗口（近 {window} 天）")
        hot = {h["path"]: h["changes"] for h in facts.get("hot_files", [])}
        rows = parse_table_rows(body)
        if hot:
            if len(rows) < 2:
                errs.append("最近热点：需要表格列出热点文件与改动次数")
            else:
                hdr = " ".join(rows[0])
                if "文件" not in hdr or "改动" not in hdr:
                    errs.append("最近热点表头必须包含「文件」「改动」")
                seen = set()
                for row in rows[1:]:
                    if len(row) < 2:
                        continue
                    path = row[0].strip("` ")
                    m = re.search(r"\d+", row[1].replace(",", ""))
                    if path not in hot:
                        errs.append(f"最近热点：文件不在 facts.hot_files 中：`{path}`")
                        continue
                    seen.add(path)
                    if not m:
                        errs.append(f"最近热点：{path} 缺少改动次数")
                    elif int(m.group(0)) != hot[path]:
                        errs.append(f"最近热点：{path} 改动次数 {m.group(0)} 与事实 {hot[path]} 不一致")
                if not seen:
                    errs.append("最近热点：没有任何一行命中 facts.hot_files")
        else:
            if not re.search(r"(无提交|没有提交|0\s*次)", body):
                errs.append("最近热点：facts.hot_files 为空时必须写明无提交记录")

    # 新手首个 PR 路线
    if "新手首个 PR 路线" in sections:
        body = sections["新手首个 PR 路线"]
        tokens = check_backtick_paths(body, "新手首个 PR 路线", facts, errs)
        steps = re.findall(r"^\s*\d+[.)]\s+", body, flags=re.M)
        if not (3 <= len(steps) <= 5):
            errs.append(f"新手首个 PR 路线：需要 3–5 个编号步骤，实际 {len(steps)} 个")
        distinct_paths = {t for t in tokens if path_exists(t, facts)}
        if len(distinct_paths) < 2:
            errs.append("新手首个 PR 路线：至少引用 2 个仓库内真实路径")
        pairs = {(m.group(1).lstrip("./").strip("`"), int(m.group(2)))
                 for m in re.finditer(r"`?([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):(\d+)`?", body)}
        todos = {(t["path"], t["line"]) for t in facts.get("todos", [])}
        if todos:
            if not (pairs & todos):
                errs.append("新手首个 PR 路线：没有引用 facts.todos 中真实存在的 `路径:行号`")
        else:
            if not re.search(r"(未检测到|没有|无)[^。\n]{0,12}TODO|TODO[^。\n]{0,8}(未检测|无|0)", body):
                errs.append("新手首个 PR 路线：未检测到 TODO 时须明确写出“未检测到 TODO”，且不得把猜测写成待修缺陷")
            tests = set(facts.get("tests", {}).get("files", []))
            docs = set(facts.get("docs", []))
            if not (distinct_paths & (tests | docs)):
                errs.append("新手首个 PR 路线：无 TODO 时至少要指向一个真实测试或文档路径")

    # 维护者注记
    if "维护者注记" in sections:
        body = sections["维护者注记"]
        tokens = check_backtick_paths(body, "维护者注记", facts, errs)
        for phrase in BANNED:
            if phrase in body:
                errs.append(f"维护者注记出现空话句式：“{phrase}”")
        numbers = set()
        for key in ("file_count",):
            if key in repo:
                numbers.add(str(repo[key]))
        numbers.update(str(facts.get("todo_count", "")))
        numbers.update(str(len(facts.get("ci", []))))
        numbers.update(str(facts.get("tests", {}).get("count", "")))
        numbers.update(str(h.get("changes")) for h in facts.get("hot_files", []))
        numbers.update(str(facts.get("window_days", "")))
        body_nums = set(re.findall(r"\d+", body))
        has_fact_num = bool(body_nums & numbers)
        known_paths = {t for t in tokens if path_exists(t, facts)}
        has_evidenced_path = bool(known_paths & (
            {h["path"] for h in facts.get("hot_files", [])}
            | {t["path"] for t in facts.get("todos", [])}
            | set(facts.get("tests", {}).get("files", []))
            | set(facts.get("docs", []))
        ))
        if not (has_fact_num or has_evidenced_path):
            errs.append("维护者注记：至少引用一个可回查的事实（文件数/测试数/TODO 数/热点路径/测试或文档路径）")

    errs.extend(check_facts_package(facts, facts_path, map_path))
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate repo-onboarding-map（纯文本与事实包交付）")
    ap.add_argument("map", type=Path)
    ap.add_argument("--facts", type=Path, required=True, help="analyze_repo.py 生成的 facts.json（正式交付物）")
    args = ap.parse_args()

    if not args.map.exists():
        print(f"FAIL：文件不存在：{args.map}")
        return 1
    if not args.facts.exists():
        print(f"FAIL：facts 不存在：{args.facts}")
        return 1
    facts = json.loads(args.facts.read_text(encoding="utf-8"))
    errs = validate(args.map, facts, args.facts)
    if errs:
        print(f"FAIL：{args.map} 有 {len(errs)} 项未通过")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"PASS：{args.map} 通过全部硬门禁")
    return 0


if __name__ == "__main__":
    sys.exit(main())
