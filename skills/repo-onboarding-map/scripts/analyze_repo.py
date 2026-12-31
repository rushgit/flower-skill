#!/usr/bin/env python3
"""Collect deterministic, verifiable facts from a local git repository.

Usage:
    python3 analyze_repo.py <repo_path_or_url> [--json facts.json] [--days 90]

The output is a JSON fact sheet consumed by repo-onboarding-map's writer and
validator. Every command, path, hot-file count and TODO in the final map must
be traceable to this fact sheet. Standard library only; offline once cloned.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "venv", ".venv", "env", "dist",
    "build", ".next", ".nuxt", "target", "vendor", "__pycache__", ".idea",
    ".vscode", ".tox", ".mypy_cache", ".pytest_cache", "coverage", ".cache",
    "out", ".gradle", ".terraform", ".workbuddy",
}


def gitignored_dirs(repo: Path) -> set[str]:
    """把 .gitignore 里的目录规则（如 `.workbuddy/`）也纳入忽略集合。

    否则工具数据目录会被当成仓库源码扫进事实包，产出并不存在的命令与入口。
    """
    out: set[str] = set()
    gitignore = repo / ".gitignore"
    if not gitignore.is_file():
        return out
    for line in gitignore.read_text(encoding="utf-8", errors="ignore").splitlines():
        rule = line.strip()
        if not rule or rule.startswith(("#", "!")):
            continue
        rule = rule.strip("/")
        if "/" in rule or any(c in rule for c in "*?["):
            continue
        out.add(rule)
    return out

LANG_BY_EXT = {
    ".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
    ".c": "C", ".h": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++",
    ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".sh": "Shell", ".bash": "Shell",
    ".css": "CSS", ".scss": "CSS", ".html": "HTML", ".vue": "Vue",
    ".sql": "SQL", ".lua": "Lua", ".dart": "Dart", ".r": "R", ".R": "R",
}

TEXT_EXT = set(LANG_BY_EXT) | {
    ".md", ".markdown", ".json", ".toml", ".yaml", ".yml", ".ini", ".cfg",
    ".txt", ".xml", ".gradle", ".cmake", ".dockerfile", ".env", ".properties",
}

COMMAND_RUNNERS = (
    "python3 ", "python ", "npm ", "npx ", "pnpm ", "yarn ", "pip3 ", "pip ",
    "uv ", "poetry ", "pytest", "make ", "cargo ", "go ", "node ", "bash ",
    "sh ", "git ", "deno ", "bun ", "mkdir ", "cp ", "docker ", "docker-compose ",
)

TEST_PATTERNS = [
    re.compile(r"^test_.*\.py$"), re.compile(r"^.*_test\.py$"),
    re.compile(r"^.*\.(test|spec)\.(js|jsx|ts|tsx|mjs|cjs)$"),
    re.compile(r"^.*_test\.go$"), re.compile(r"^.*Test\.java$"),
]
TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs"}

TODO_RE = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b[:：\s-]*(.*)")
HEADING_RE = re.compile(r"^#{1,6}\s+")


def run(cmd: list[str], cwd: Path | None = None) -> str:
    try:
        out = subprocess.run(
            cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
            timeout=30, check=False,
        )
        return out.stdout.strip() if out.stdout else ""
    except Exception:
        return ""


def is_url(value: str) -> bool:
    return bool(re.match(r"^(https?://|git@|ssh://|git://)", value))


def normalize_remote(url: str) -> str:
    if not url:
        return ""
    m = re.match(r"^git@([^:]+):(.+?)(\.git)?$", url)
    if m:
        return f"https://{m.group(1)}/{m.group(2)}"
    if url.startswith("ssh://"):
        url = "https://" + url[len("ssh://"):]
        url = re.sub(r"^[^@]+@", "", url)
    return re.sub(r"\.git$", "", url)


def resolve_repo(target: str) -> tuple[Path, tempfile.TemporaryDirectory | None]:
    if not is_url(target):
        path = Path(target).expanduser().resolve()
        if not path.is_dir():
            raise SystemExit(f"error: repository path not found: {path}")
        return path, None
    tmp = tempfile.TemporaryDirectory(prefix="repo-map-clone-")
    dest = Path(tmp.name) / "repo"
    out = subprocess.run(
        ["git", "clone", "--quiet", target, str(dest)],
        capture_output=True, text=True, timeout=120,
    )
    if out.returncode != 0:
        tmp.cleanup()
        raise SystemExit(f"error: git clone failed: {out.stderr.strip()}")
    return dest, tmp


def git_visible_files(repo: Path) -> list[str] | None:
    """List tracked plus untracked-but-not-ignored files.

    Facts must describe the repository, not whatever local artifacts happen to sit
    in the working directory (runs/, outputs/, editor data). When git is available
    we ask git for its own view; .gitignore globs like `*.miora` are honoured too.
    """
    if not (repo / ".git").exists():
        return None
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=str(repo), capture_output=True, text=True, timeout=60, check=False,
        )
    except Exception:
        return None
    if out.returncode != 0:
        return None
    files: list[str] = []
    for entry in out.stdout.split("\0"):
        p = entry.strip()
        if not p or not (repo / p).is_file():
            continue
        if set(p.split("/")[:-1]) & IGNORE_DIRS:
            continue
        files.append(p.replace(os.sep, "/"))
    return sorted(set(files))


def walk_files(repo: Path) -> tuple[list[str], list[str]]:
    files: list[str] = []
    dirs: list[str] = []
    git_files = git_visible_files(repo)
    if git_files is not None:
        files = git_files
        dirs = sorted({"/".join(f.split("/")[: i]) for f in files for i in range(1, f.count("/") + 1)})
        return files, dirs
    for root, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS)
        rel_root = os.path.relpath(root, repo)
        for d in dirnames:
            rel = d if rel_root == "." else f"{rel_root}/{d}"
            dirs.append(rel.replace(os.sep, "/"))
        for f in sorted(filenames):
            rel = f if rel_root == "." else f"{rel_root}/{f}"
            files.append(rel.replace(os.sep, "/"))
    return sorted(files), sorted(dirs)


def read_text(path: Path, limit: int = 400_000) -> str:
    try:
        raw = path.read_bytes()
    except OSError:
        return ""
    if b"\x00" in raw[:1024] or len(raw) > limit:
        return ""
    try:
        return raw.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def detect_license(repo: Path, files: list[str]) -> str:
    for name in files:
        if "/" not in name and name.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
            text = read_text(repo / name, 60_000).lower()
            if "mit license" in text or "permission is hereby granted, free of charge" in text:
                return "MIT"
            if "apache license" in text:
                return "Apache-2.0"
            if "gnu general public license" in text:
                return "GPL"
            if "bsd" in text:
                return "BSD"
            return "See " + name
    return "未声明"


def detect_languages(files: list[str]) -> tuple[str, list[dict]]:
    counts: Counter[str] = Counter()
    for f in files:
        ext = Path(f).suffix
        lang = LANG_BY_EXT.get(ext) or LANG_BY_EXT.get(ext.lower())
        if lang:
            counts[lang] += 1
    total = sum(counts.values()) or 1
    langs = [
        {"name": name, "files": n, "share": round(n / total, 3)}
        for name, n in counts.most_common()
    ]
    return (langs[0]["name"] if langs else "未识别"), langs


def top_level(files: list[str]) -> list[str]:
    entries = set()
    for f in files:
        head, _, rest = f.partition("/")
        entries.add(head + "/" if rest else head)
    return sorted(entries)


def parse_package_json(repo: Path, commands: list[str], entry_points: list[str]) -> dict:
    info = {}
    path = repo / "package.json"
    if not path.is_file():
        return info
    try:
        data = json.loads(read_text(path, 100_000) or "{}")
    except json.JSONDecodeError:
        return info
    deps = set()
    for field in ("dependencies", "devDependencies", "peerDependencies"):
        block = data.get(field)
        if isinstance(block, dict):
            deps.update(str(k).lower() for k in block)
    info["deps"] = sorted(deps)
    if isinstance(data.get("main"), str):
        info["has_main"] = True
    if data.get("bin"):
        info["has_bin"] = True
    scripts = data.get("scripts") or {}
    if isinstance(scripts, dict):
        info["scripts"] = {k: str(v) for k, v in scripts.items()}
        for key in scripts:
            if key == "test":
                commands.append("npm test")
            elif key in ("start",):
                commands.append("npm start")
            commands.append(f"npm run {key}")
    commands.append("npm install")
    for field in ("main", "module", "bin"):
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            entry_points.append(value.strip().lstrip("./"))
        elif isinstance(value, dict):
            for v in value.values():
                if isinstance(v, str) and v.strip():
                    entry_points.append(v.strip().lstrip("./"))
    return info


def parse_pyproject(repo: Path, commands: list[str]) -> dict:
    info = {}
    path = repo / "pyproject.toml"
    if not path.is_file():
        return info
    text = read_text(path)
    info["has_pyproject"] = True
    for m in re.finditer(r"^\s*([A-Za-z0-9_.-]+)\s*=\s*[\"'][^\"']*[\"']\s*$", text, re.M):
        pass
    section = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s.strip("[]").strip()
            continue
        if section in ("project.scripts", "tool.poetry.scripts"):
            m = re.match(r"^([A-Za-z0-9_.-]+)\s*=", s)
            if m:
                commands.append(m.group(1))
    if "pytest" in text or "[tool.pytest" in text or "[tool.pytest.ini_options]" in text:
        info["pytest_config"] = True
    return info


def parse_makefile(repo: Path, commands: list[str]) -> list[str]:
    targets: list[str] = []
    path = repo / "Makefile"
    if not path.is_file():
        return targets
    for line in read_text(path).splitlines():
        m = re.match(r"^([A-Za-z0-9_][A-Za-z0-9_.-]*)\s*:(?!=)", line)
        if m and m.group(1) not in targets:
            targets.append(m.group(1))
            commands.append(f"make {m.group(1)}")
    return targets


def extract_readme_commands(repo: Path, commands: list[str]) -> list[str]:
    found: list[str] = []
    for name in ("README.md", "README.rst", "README.txt", "readme.md"):
        path = repo / name
        if not path.is_file():
            continue
        text = read_text(path)
        blocks = re.findall(r"```[A-Za-z0-9_-]*\n(.*?)```", text, flags=re.S)
        for block in blocks:
            for raw in block.splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or line.startswith("//"):
                    continue
                line = re.sub(r"^\$\s+", "", line)
                if line.startswith(">"):
                    continue
                if not line.startswith(COMMAND_RUNNERS) or len(line) > 240:
                    continue
                if line.startswith(("git clone", "git remote")):
                    continue
                if re.match(r"^(npm|pnpm|yarn)\s+(install|add|i)\s+\S", line) and not re.search(r"\s(--?\w|-[A-Za-z])", line):
                    continue  # installing a third-party package, not this repo
                if line not in commands:
                    commands.append(line)
                found.append(line)
        break
    return found


def detect_tests(repo: Path, files: list[str], commands: list[str], pkg: dict) -> dict:
    """Count actual test specs; skip fixtures, support helpers and non-code assets."""
    skip_dirs = {"fixtures", "fixture", "__snapshots__", "support", "helpers", "helper", "mocks", "__mocks__"}
    test_files = []
    for f in files:
        parts = f.split("/")
        base = parts[-1]
        dirs = set(parts[:-1])
        is_test_dir = bool(dirs & TEST_DIR_NAMES) or f.startswith(("test/", "tests/"))
        if any(d in skip_dirs for d in dirs):
            continue
        if not (is_test_dir or any(p.match(base) for p in TEST_PATTERNS)):
            continue
        ext = Path(base).suffix.lower()
        if ext not in (".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".java", ".rs", ".rb", ".php", ".cs"):
            continue
        if base in ("conftest.py", "__init__.py"):
            continue
        test_files.append(f)

    frameworks: list[str] = []
    deps = set(pkg.get("deps", []))
    scripts_text = " ".join(str(v).lower() for v in pkg.get("scripts", {}).values())
    has_py = any(f.endswith(".py") for f in test_files)
    js_dep_map = [
        ("mocha", "mocha"), ("jest", "jest"), ("vitest", "vitest"),
        ("tap", "tap"), ("ava", "ava"), ("jasmine", "jasmine"),
        ("uvu", "uvu"), ("@playwright/test", "playwright"), ("cypress", "cypress"),
    ]
    if any(f.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")) for f in test_files):
        found = [label for dep, label in js_dep_map if dep in deps or (dep in ("mocha", "jest", "vitest", "ava", "jasmine", "uvu") and dep in scripts_text)]
        if not found:
            found = ["jest/vitest"]
        frameworks.extend(found)
        if "supertest" in deps:
            frameworks.append("supertest")
    if has_py:
        frameworks.append("pytest")
        if "pytest" not in commands:
            commands.append("pytest")
    if (repo / "go.mod").is_file():
        frameworks.append("go test")
        for c in ("go test ./...", "go build ./..."):
            if c not in commands:
                commands.append(c)
    if (repo / "Cargo.toml").is_file():
        frameworks.append("cargo test")
        for c in ("cargo test", "cargo build"):
            if c not in commands:
                commands.append(c)
    if pkg.get("scripts"):
        if "test" in pkg["scripts"] and "npm test" not in commands:
            commands.append("npm test")
    return {"files": test_files, "frameworks": frameworks}


def detect_script_commands(files: list[str], commands: list[str]) -> list[str]:
    entries: list[str] = []
    for f in files:
        parts = f.split("/")
        if "scripts" not in parts and parts[0] not in ("scripts", "bin"):
            continue
        if f.endswith(".py"):
            cmd = f"python3 {f}"
        elif f.endswith(".sh"):
            cmd = f"bash {f}"
        elif f.endswith((".js", ".mjs", ".cjs")):
            cmd = f"node {f}"
        else:
            continue
        if cmd not in commands:
            commands.append(cmd)
        entries.append(f)
    return entries


def detect_entry_points(files: list[str], extra: list[str], script_entries: list[str], pkg: dict) -> list[str]:
    existing = set(files)
    secondary_dirs = {"examples", "example", "samples", "sample", "demo", "demos", "benchmarks", "benchmark", "test", "tests", "fixtures", "docs", "doc"}
    primary: list[str] = []
    secondary: list[str] = []
    for e in extra:
        e = e.lstrip("./")
        if e in existing and e not in primary:
            primary.append(e)
    for f in files:
        base = Path(f).name
        parts = set(f.split("/"))
        if base in ("main.py", "__main__.py", "app.py", "cli.py", "manage.py", "main.go", "main.rs", "index.js", "index.mjs", "index.cjs", "index.ts", "index.tsx", "server.js", "app.js"):
            (secondary if parts & secondary_dirs else primary).append(f)
        elif base == "main.go" and "cmd" in parts:
            primary.append(f)
        elif f.startswith("bin/") and "." not in base:
            primary.append(f)
    for e in script_entries:
        (primary if not (set(e.split("/")) & secondary_dirs) else secondary).append(e)
    # Prefer real entry files; fall back to example/test entries only when nothing else exists.
    ordered = primary if primary else secondary
    out = []
    for c in dict.fromkeys(ordered):
        if c in existing and c not in out:
            out.append(c)
    return out[:12]


def detect_ci(files: list[str]) -> list[str]:
    out = []
    for f in files:
        if re.match(r"^\.github/workflows/.+\.ya?ml$", f) or f in (".gitlab-ci.yml", ".circleci/config.yml", "azure-pipelines.yml", ".travis.yml"):
            out.append(f)
    return out


def detect_todos(repo: Path, files: list[str]) -> list[dict]:
    """Find TODO/FIXME markers in comments or Markdown lists, never in code strings."""
    todos: list[dict] = []
    for f in files:
        ext = Path(f).suffix
        is_md = ext.lower() in (".md", ".markdown")
        if not is_md and ext and ext.lower() not in TEXT_EXT and Path(f).name.lower() not in ("dockerfile", "makefile"):
            continue
        path = repo / f
        try:
            if path.stat().st_size > 300_000:
                continue
        except OSError:
            continue
        text = read_text(path)
        if not text:
            continue
        in_fence = False
        for idx, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if is_md and stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or not stripped:
                continue
            segment = ""
            if is_md:
                if re.match(r"^([-*+]\s+|>\s*|\d+[.)]\s+)?(TODO|FIXME|XXX|HACK)\b", stripped, re.I):
                    segment = stripped
            else:
                cpos = len(line)
                for marker in ("#", "//", "/*", "<!--", "--"):
                    pos = line.find(marker)
                    if pos != -1 and pos < cpos:
                        cpos = pos
                if cpos < len(line):
                    segment = line[cpos:]
            if not segment:
                continue
            m = TODO_RE.search(segment)
            if not m:
                continue
            # Skip documentation labels such as "TODO/FIXME：..." or "TODO*" not followed by a task
            tail = segment[m.start() + len(m.group(1)): m.start() + len(m.group(1)) + 3]
            if tail.startswith(("/", "*")):
                continue
            body = re.sub(r"\s+", " ", m.group(2)).strip(" :：-*")
            if not body:
                continue
            todos.append({
                "path": f, "line": idx, "kind": m.group(1),
                "text": (m.group(1) + ": " + body).strip()[:160],
            })
            if len(todos) >= 200:
                return todos
    return todos


def git_info(repo: Path, days: int, files: set[str] | None = None) -> dict:
    info = {
        "commit": "", "branch": "", "remote_url": "", "last_commit_date": "",
        "window_days": days, "window_commits": 0, "hot_files": [],
    }
    if not (repo / ".git").exists():
        return info
    info["commit"] = run(["git", "rev-parse", "HEAD"], repo)
    info["branch"] = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo)
    info["remote_url"] = normalize_remote(run(["git", "remote", "get-url", "origin"], repo))
    info["last_commit_date"] = run(["git", "log", "-1", "--format=%cs"], repo)
    since = f"{max(days, 1)} days ago"
    log = run(["git", "log", f"--since={since}", "--pretty=format:__C__", "--name-only"], repo)
    if log:
        commits = log.count("__C__")
        counts: Counter[str] = Counter()
        for line in log.splitlines():
            line = line.strip()
            if not line or line == "__C__":
                continue
            if line.startswith("__C__"):
                line = line[5:].strip()
            if line and not line.startswith(".") and (files is None or line in files):
                counts[line] += 1
        info["window_commits"] = commits
        info["hot_files"] = [
            {"path": p, "changes": n}
            for p, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ]
    return info


def analyze(repo: Path, days: int) -> dict:
    IGNORE_DIRS.update(gitignored_dirs(repo))
    files, dirs = walk_files(repo)
    commands: list[str] = []
    extra_entry: list[str] = []
    pkg = parse_package_json(repo, commands, extra_entry)
    pyproject = parse_pyproject(repo, commands)
    make_targets = parse_makefile(repo, commands)
    readme_commands = extract_readme_commands(repo, commands)
    script_entries = detect_script_commands(files, commands)
    tests = detect_tests(repo, files, commands, pkg)
    entry_points = detect_entry_points(files, extra_entry, script_entries, pkg)
    docs = [f for f in files if Path(f).name.lower() in ("readme.md", "readme.rst", "readme.txt", "contributing.md", "changelog.md", "license", "license.md") or f.lower().startswith("docs/")]
    todos = detect_todos(repo, files)
    git = git_info(repo, days, set(files))

    manifests = []
    for f in files:
        if "/" not in f and f in ("package.json", "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "Makefile", "Cargo.toml", "go.mod", "composer.json", "Gemfile", "pom.xml", "build.gradle", "Dockerfile", "docker-compose.yml"):
            manifests.append(f)

    primary_lang, languages = detect_languages(files)
    dirs_info = []
    for d in dirs:
        if "/" in d:
            continue
        count = sum(1 for f in files if f.startswith(d + "/"))
        dirs_info.append({"path": d, "files": count})

    license_name = detect_license(repo, files)
    remote = git["remote_url"]
    name = repo.name if not remote else remote.rstrip("/").split("/")[-1]

    return {
        "schema": "repo-onboarding-map/v1",
        "generated_at": dt.date.today().isoformat(),
        "repo": {
            "name": name,
            "path": str(repo),
            "remote_url": remote,
            "commit": git["commit"],
            "short_commit": git["commit"][:12],
            "branch": git["branch"],
            "last_commit_date": git["last_commit_date"],
            "license": license_name,
            "primary_language": primary_lang,
            "languages": languages,
            "file_count": len(files),
            "top_level": top_level(files),
            "directories": dirs_info,
        },
        "manifests": manifests,
        "package_json": pkg,
        "pyproject": pyproject,
        "make_targets": make_targets,
        "commands": list(dict.fromkeys(commands)),
        "readme_commands": readme_commands,
        "script_entries": script_entries,
        "entry_points": entry_points,
        "tests": {"files": tests["files"], "count": len(tests["files"]), "frameworks": tests["frameworks"]},
        "ci": detect_ci(files),
        "docs": sorted(docs),
        "hot_files": git["hot_files"],
        "window_days": days,
        "window_commits": git["window_commits"],
        "todos": todos,
        "todo_count": len(todos),
        "paths": sorted(set(files) | set(dirs)),
        "files": files,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Collect verifiable facts from a repository")
    ap.add_argument("repo", help="local path or git URL")
    ap.add_argument("--json", dest="json_path", type=Path, default=None, help="write JSON facts to this path")
    ap.add_argument("--days", type=int, default=90, help="hot-file window in days, default 90")
    args = ap.parse_args()

    repo, tmp = resolve_repo(args.repo)
    try:
        facts = analyze(repo, args.days)
    finally:
        if tmp is not None:
            tmp.cleanup()
    payload = json.dumps(facts, ensure_ascii=False, indent=2)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(payload + "\n", encoding="utf-8")
        print(f"Wrote {args.json_path}")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
