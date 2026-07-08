#!/usr/bin/env python3
"""
inventory.py — Phase 2 Recon.

Walks the repo using Glob/Grep patterns (never full-file reads except for
manifests) and produces .readme-agents-doc/inventory.json following
templates/inventory.schema.json.

Env:
  RTK_MODE=on|off   (informational — parent orchestrator wraps shell w/ rtk)
  SG_MODE=on|off    (ast-grep for structural checks when needed)

Usage:
  inventory.py [--repo PATH] [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "target", "dist", "build", ".venv", "venv",
             ".tox", "__pycache__", ".next", ".nuxt", "vendor", ".readme-agents-doc",
             "coverage", ".mypy_cache", ".pytest_cache"}

LANG_EXTS = {
    "Python": [".py"],
    "JavaScript": [".js", ".jsx", ".mjs", ".cjs"],
    "TypeScript": [".ts", ".tsx"],
    "Rust": [".rs"],
    "Go": [".go"],
    "Ruby": [".rb"],
    "Java": [".java"],
    "Kotlin": [".kt", ".kts"],
    "C": [".c", ".h"],
    "C++": [".cc", ".cpp", ".cxx", ".hpp"],
    "C#": [".cs"],
    "PHP": [".php"],
    "Swift": [".swift"],
    "Shell": [".sh", ".bash", ".zsh"],
    "HTML": [".html", ".htm"],
    "CSS": [".css", ".scss", ".sass"],
}

FRAMEWORK_FINGERPRINTS = {
    "fastapi": ["fastapi"],
    "flask": ["flask"],
    "django": ["django"],
    "starlette": ["starlette"],
    "pyramid": ["pyramid"],
    "react": ["react", "react-dom"],
    "next": ["next"],
    "vue": ["vue"],
    "nuxt": ["nuxt"],
    "svelte": ["svelte"],
    "angular": ["@angular/core"],
    "express": ["express"],
    "koa": ["koa"],
    "nest": ["@nestjs/core"],
    "actix-web": ["actix-web"],
    "axum": ["axum"],
    "rocket": ["rocket"],
    "tokio": ["tokio"],
    "gin": ["github.com/gin-gonic/gin"],
    "echo": ["github.com/labstack/echo"],
    "fiber": ["github.com/gofiber/fiber"],
    "rails": ["rails"],
    "sinatra": ["sinatra"],
    "spring-boot": ["org.springframework.boot"],
    "laravel": ["laravel/framework"],
}

DATASTORE_HINTS = {
    "postgres": ["psycopg", "pg", "postgres", "pg_", "postgresql", "aurora-postgres"],
    "mysql": ["mysql", "mysql2", "mariadb"],
    "sqlite": ["sqlite", "sqlite3", "better-sqlite3"],
    "redis": ["redis", "ioredis"],
    "mongodb": ["mongodb", "mongoose", "pymongo"],
    "dynamodb": ["dynamodb", "boto3.*dynamodb"],
    "s3": ["boto3", "@aws-sdk/client-s3"],
    "elasticsearch": ["elasticsearch", "@elastic/elasticsearch"],
    "kafka": ["kafka-python", "confluent-kafka", "kafkajs"],
}


def run(cmd, cwd=None, timeout=30):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, check=False)
        return r.returncode, r.stdout, r.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return 127, "", str(e)


def has_tool(name):
    return run(["which", name])[0] == 0


def walk_repo(root: Path):
    """Yield paths, skipping heavy dirs."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            yield Path(dirpath) / fn


def count_languages(root: Path) -> list[dict]:
    counts: dict[str, int] = {}
    lines: dict[str, int] = {}
    for p in walk_repo(root):
        for lang, exts in LANG_EXTS.items():
            if p.suffix.lower() in exts:
                counts[lang] = counts.get(lang, 0) + 1
                try:
                    lines[lang] = lines.get(lang, 0) + sum(1 for _ in p.open(errors="ignore"))
                except OSError:
                    pass
                break
    total = sum(counts.values()) or 1
    result = []
    for lang, cnt in sorted(counts.items(), key=lambda kv: -kv[1]):
        result.append({
            "name": lang,
            "file_count": cnt,
            "line_count": lines.get(lang, 0),
            "primary": cnt / total > 0.3,
        })
    if result and not any(l["primary"] for l in result):
        result[0]["primary"] = True
    return result


def detect_manifests(root: Path) -> list[dict]:
    manifests = []
    m_candidates = [
        ("package.json", "package.json"),
        ("pyproject.toml", "pyproject.toml"),
        ("setup.py", "setup.py"),
        ("setup.cfg", "setup.py"),
        ("Cargo.toml", "Cargo.toml"),
        ("go.mod", "go.mod"),
        ("Gemfile", "Gemfile"),
        ("pom.xml", "pom.xml"),
        ("build.gradle", "build.gradle"),
        ("build.gradle.kts", "build.gradle"),
        ("composer.json", "composer.json"),
        ("Makefile", "Makefile"),
        ("Justfile", "Justfile"),
        ("Taskfile.yml", "Taskfile.yml"),
        ("Taskfile.yaml", "Taskfile.yml"),
    ]
    for filename, kind in m_candidates:
        p = root / filename
        if p.exists():
            fields = {}
            try:
                if kind == "package.json":
                    data = json.loads(p.read_text())
                    fields = {k: data.get(k) for k in
                              ["name", "version", "description", "scripts", "dependencies",
                               "devDependencies", "peerDependencies", "engines"]
                              if k in data}
                elif kind == "pyproject.toml":
                    text = p.read_text(errors="replace")
                    fields = {
                        "name": _re_scalar(text, r'^\s*name\s*=\s*"([^"]+)"'),
                        "version": _re_scalar(text, r'^\s*version\s*=\s*"([^"]+)"'),
                        "description": _re_scalar(text, r'^\s*description\s*=\s*"([^"]+)"'),
                        "python_requires": _re_scalar(text, r'requires-python\s*=\s*"([^"]+)"'),
                    }
                elif kind == "Cargo.toml":
                    text = p.read_text(errors="replace")
                    fields = {
                        "name": _re_scalar(text, r'^\s*name\s*=\s*"([^"]+)"'),
                        "version": _re_scalar(text, r'^\s*version\s*=\s*"([^"]+)"'),
                        "description": _re_scalar(text, r'^\s*description\s*=\s*"([^"]+)"'),
                        "edition": _re_scalar(text, r'^\s*edition\s*=\s*"([^"]+)"'),
                    }
                elif kind == "go.mod":
                    text = p.read_text(errors="replace")
                    fields = {
                        "module": _re_scalar(text, r'^module\s+(\S+)'),
                        "go_version": _re_scalar(text, r'^go\s+(\S+)'),
                    }
                elif kind == "composer.json":
                    fields = json.loads(p.read_text())
                elif kind == "Makefile":
                    text = p.read_text(errors="replace")
                    targets = re.findall(r"^([a-zA-Z0-9_.-]+)\s*:", text, re.MULTILINE)
                    fields = {"targets": [t for t in targets if not t.startswith(".")][:40]}
            except Exception as e:
                fields = {"parse_error": str(e)}
            manifests.append({"path": filename, "kind": kind, "fields": fields})
    return manifests


def _re_scalar(text, pat):
    m = re.search(pat, text, re.MULTILINE)
    return m.group(1) if m else None


def detect_frameworks(manifests: list[dict]) -> list[str]:
    frameworks = set()
    for m in manifests:
        f = m.get("fields") or {}
        deps = {}
        deps.update(f.get("dependencies", {}) or {})
        deps.update(f.get("devDependencies", {}) or {})
        deps.update(f.get("peerDependencies", {}) or {})
        dep_names = " ".join(deps.keys()) if isinstance(deps, dict) else ""

        if m["kind"] == "Cargo.toml":
            # Try full-text scan for [dependencies]
            path = Path(".") / m["path"]
            try:
                dep_names += " " + path.read_text(errors="replace")
            except OSError:
                pass
        if m["kind"] == "go.mod":
            path = Path(".") / m["path"]
            try:
                dep_names += " " + path.read_text(errors="replace")
            except OSError:
                pass
        if m["kind"] == "pyproject.toml":
            path = Path(".") / m["path"]
            try:
                dep_names += " " + path.read_text(errors="replace")
            except OSError:
                pass

        for fw, needles in FRAMEWORK_FINGERPRINTS.items():
            if any(re.search(rf"\b{re.escape(n)}\b", dep_names) for n in needles):
                frameworks.add(fw)
    return sorted(frameworks)


def detect_datastores(manifests: list[dict], root: Path) -> list[str]:
    haystack = ""
    for m in manifests:
        haystack += " " + json.dumps(m.get("fields", {}))
    # Also scan a couple compose/env files
    for name in ["docker-compose.yml", "docker-compose.yaml", ".env.example", "compose.yaml"]:
        p = root / name
        if p.exists():
            try:
                haystack += " " + p.read_text(errors="replace")
            except OSError:
                pass
    hits = set()
    for ds, hints in DATASTORE_HINTS.items():
        if any(re.search(rf"\b{h}\b", haystack, re.IGNORECASE) for h in hints):
            hits.add(ds)
    return sorted(hits)


def detect_entry_points(root: Path, languages: list[dict]) -> list[dict]:
    entries = []
    candidates = [
        ("src/main.py", "cli", "Python"),
        ("main.py", "cli", "Python"),
        ("app.py", "server", "Python"),
        ("manage.py", "cli", "Python"),
        ("wsgi.py", "server", "Python"),
        ("asgi.py", "server", "Python"),
        ("src/index.ts", "cli", "TypeScript"),
        ("src/index.js", "cli", "JavaScript"),
        ("src/main.ts", "cli", "TypeScript"),
        ("index.js", "cli", "JavaScript"),
        ("index.ts", "cli", "TypeScript"),
        ("server.js", "server", "JavaScript"),
        ("src/main.rs", "cli", "Rust"),
        ("src/lib.rs", "library", "Rust"),
        ("cmd/main.go", "cli", "Go"),
        ("main.go", "cli", "Go"),
    ]
    for path, kind, lang in candidates:
        p = root / path
        if p.exists():
            entries.append({"path": path, "kind": kind, "language": lang})
    # Also list all `cmd/*/main.go` for Go monorepos
    cmd_dir = root / "cmd"
    if cmd_dir.is_dir():
        for sub in sorted(cmd_dir.iterdir()):
            if sub.is_dir() and (sub / "main.go").exists():
                entries.append({
                    "path": f"cmd/{sub.name}/main.go",
                    "kind": "cli", "language": "Go",
                })
    return entries[:20]


def detect_ci(root: Path) -> dict:
    ghw = root / ".github" / "workflows"
    if ghw.is_dir():
        wfs = sorted(str(p.relative_to(root)) for p in ghw.glob("*.y*ml"))
        return {"provider": "github-actions", "workflows": wfs[:10], "required_checks": []}
    if (root / ".gitlab-ci.yml").exists():
        return {"provider": "gitlab-ci", "workflows": [".gitlab-ci.yml"], "required_checks": []}
    if (root / ".circleci" / "config.yml").exists():
        return {"provider": "circleci", "workflows": [".circleci/config.yml"], "required_checks": []}
    if (root / ".buildkite").is_dir():
        return {"provider": "buildkite", "workflows": [], "required_checks": []}
    if (root / "Jenkinsfile").exists():
        return {"provider": "jenkins", "workflows": ["Jenkinsfile"], "required_checks": []}
    if (root / "azure-pipelines.yml").exists():
        return {"provider": "azure-pipelines", "workflows": ["azure-pipelines.yml"], "required_checks": []}
    return {"provider": "none", "workflows": [], "required_checks": []}


def detect_test_config(root: Path, manifests: list[dict]) -> dict:
    cfg = {"framework": "", "paths": [], "coverage_target": ""}
    # Python
    if (root / "pytest.ini").exists() or (root / "pyproject.toml").exists() and _has_tool_section(
        root / "pyproject.toml", "tool.pytest"):
        cfg["framework"] = "pytest"
    # JS
    for m in manifests:
        if m["kind"] == "package.json":
            deps = m.get("fields", {}).get("devDependencies", {}) or {}
            if "jest" in deps: cfg["framework"] = "jest"
            elif "vitest" in deps: cfg["framework"] = "vitest"
            elif "mocha" in deps: cfg["framework"] = "mocha"
    # Rust / Go — built-in
    if (root / "Cargo.toml").exists() and not cfg["framework"]:
        cfg["framework"] = "cargo test"
    if (root / "go.mod").exists() and not cfg["framework"]:
        cfg["framework"] = "go test"

    for candidate in ["tests", "test", "__tests__", "spec"]:
        p = root / candidate
        if p.is_dir():
            cfg["paths"].append(candidate)
    return cfg


def _has_tool_section(path: Path, section: str) -> bool:
    try:
        return section in path.read_text(errors="replace")
    except OSError:
        return False


def detect_style_config(root: Path) -> dict:
    cfg = {"formatter": "", "linter": "", "config_files": []}
    checks = [
        (".prettierrc", ".prettierrc.js", ".prettierrc.json", ".prettierrc.yml"),
        (".eslintrc", ".eslintrc.js", ".eslintrc.json", ".eslintrc.yml", "eslint.config.js"),
        (".ruff.toml", "ruff.toml"),
        (".flake8",),
        ("pyproject.toml",),
        ("rustfmt.toml", ".rustfmt.toml"),
        (".golangci.yml", ".golangci.yaml"),
    ]
    for group in checks:
        for name in group:
            p = root / name
            if p.exists():
                cfg["config_files"].append(name)
                low = name.lower()
                if "prettier" in low: cfg["formatter"] = "prettier"
                if "eslint" in low: cfg["linter"] = "eslint"
                if "ruff" in low: cfg["linter"] = "ruff"; cfg["formatter"] = "ruff"
                if "flake" in low: cfg["linter"] = "flake8"
                if "rustfmt" in low: cfg["formatter"] = "rustfmt"
                if "golangci" in low: cfg["linter"] = "golangci-lint"
    return cfg


def detect_directory_map(root: Path) -> list[dict]:
    result = []
    for entry in sorted(root.iterdir()):
        if entry.name in SKIP_DIRS or entry.name.startswith("."):
            continue
        if entry.is_dir():
            file_count = sum(1 for _ in entry.rglob("*") if _.is_file())
            result.append({
                "path": entry.name + "/",
                "purpose": guess_dir_purpose(entry.name),
                "file_count": file_count,
            })
    return result[:25]


def guess_dir_purpose(name: str) -> str:
    mapping = {
        "src": "primary source", "lib": "library code", "cmd": "CLI entry points",
        "internal": "internal-only packages", "pkg": "public packages",
        "app": "application code", "api": "API layer", "web": "web frontend",
        "server": "server code", "client": "client code", "cli": "CLI",
        "tests": "tests", "test": "tests", "__tests__": "tests", "spec": "specs",
        "docs": "documentation", "doc": "documentation",
        "scripts": "helper scripts", "bin": "executables",
        "config": "configuration", "conf": "configuration",
        "migrations": "database migrations", "db": "database",
        "assets": "static assets", "static": "static assets", "public": "public assets",
        "examples": "usage examples", "example": "usage examples", "samples": "samples",
        ".github": "GitHub metadata", "deploy": "deployment", "infra": "infrastructure",
    }
    return mapping.get(name.lower(), "")


def detect_monorepo(root: Path) -> dict:
    scopes = []
    for candidate in ["packages", "apps", "services", "libs", "crates", "modules"]:
        p = root / candidate
        if p.is_dir():
            for sub in sorted(p.iterdir()):
                if sub.is_dir() and not sub.name.startswith("."):
                    scopes.append({
                        "path": f"{candidate}/{sub.name}",
                        "kind": candidate,
                        "one_liner": "",
                    })
    return {"is_monorepo": len(scopes) > 1, "scopes": scopes[:30]}


def detect_git_remote(root: Path) -> dict:
    rc, out, _ = run(["git", "config", "--get", "remote.origin.url"], cwd=root)
    if rc != 0 or not out.strip():
        return {}
    url = out.strip()
    m = re.match(r"(?:https?://|git@)([^/:]+)[/:]([^/]+)/(.+?)(?:\.git)?$", url)
    if not m:
        return {"url": url}
    host, owner, repo = m.groups()
    return {"host": host, "owner": owner, "repo": repo, "url": url}


def detect_license(root: Path) -> dict:
    for name in ["LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "LICENCE"]:
        p = root / name
        if p.exists():
            text = p.read_text(errors="replace")[:500]
            lic_name = "unknown"
            if re.search(r"MIT License", text): lic_name = "MIT"
            elif re.search(r"Apache License, Version 2\.0", text): lic_name = "Apache-2.0"
            elif re.search(r"GNU General Public License", text): lic_name = "GPL"
            elif re.search(r"BSD 3-Clause", text): lic_name = "BSD-3-Clause"
            elif re.search(r"BSD 2-Clause", text): lic_name = "BSD-2-Clause"
            elif re.search(r"Mozilla Public License", text): lic_name = "MPL-2.0"
            return {"name": lic_name, "path": name}
    return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", default=".readme-agents-doc/inventory.json")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)

    languages = count_languages(root)
    manifests = detect_manifests(root)
    frameworks = detect_frameworks(manifests)
    datastores = detect_datastores(manifests, root)
    entry_points = detect_entry_points(root, languages)
    ci = detect_ci(root)
    test_config = detect_test_config(root, manifests)
    style_config = detect_style_config(root)
    directory_map = detect_directory_map(root)
    monorepo = detect_monorepo(root)
    git_remote = detect_git_remote(root)
    license_info = detect_license(root)

    inv = {
        "generated_at": dt.datetime.utcnow().isoformat() + "Z",
        "project_name": root.name,
        "project_slug": root.name.lower().replace(" ", "-"),
        "root_path": str(root),
        "languages": languages,
        "manifests": manifests,
        "frameworks": frameworks,
        "entry_points": entry_points,
        "datastores": datastores,
        "external_services": [],
        "commands": {"build": [], "test": [], "lint": [], "run": [], "other": []},
        "ci": ci,
        "test_config": test_config,
        "style_config": style_config,
        "directory_map": directory_map,
        "monorepo": monorepo,
        "license": license_info,
        "git_remote": git_remote,
    }
    out.write_text(json.dumps(inv, indent=2))
    print(f"[inventory] wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
