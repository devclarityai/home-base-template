#!/usr/bin/env python3
"""home_base.py - deterministic helpers for a Claude Code home base repo.

The skills (home-base-setup, home-base-doctor) do the talking; this script does
the parts that must be exact. Standard library only, Python 3.9+, any OS.

Commands (run from anywhere inside the repo):
  validate                Check home-base.json against the schema.
  apply [--dry-run]       Write the team-level config the manifest implies:
                          .mcp.json (project-scope servers), .claude/settings.json
                          (marketplaces + enabled plugins), CLAUDE.md placeholders,
                          and the generated block in 00-context/tools.md.
                          Merges; never drops keys it did not write.
  plan-user               Print, as JSON, the per-user steps (marketplace adds,
                          plugin installs, user-scope MCP adds) for the skill to
                          run one by one with the user's OK.
  personal                Create personal/ from the skeleton and git init it.
                          Never overwrites existing files. No remote work.
  doctor [--json]         Compare what the manifest requires with what this
                          machine has installed and connected.
  touch                   Set lastChecked in personal/home-base.local.json.

Secrets never go in home-base.json. MCP env vars and headers are listed by NAME;
values live in each user's environment or user-scope config.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
SKELETON = SKILL_DIR / "references" / "personal-skeleton"

MANIFEST = "home-base.json"
GEN_START = "<!-- home-base:generated:start -->"
GEN_END = "<!-- home-base:generated:end -->"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
VALID_TRANSPORTS = {"http", "sse", "stdio"}
VALID_SCOPES = {"project", "user"}


# ---------------------------------------------------------------- repo + io

def find_root(start: Path | None = None) -> Path:
    """Walk up from cwd (or start) to the folder holding home-base.json."""
    here = (start or Path.cwd()).resolve()
    for p in [here, *here.parents]:
        if (p / MANIFEST).is_file():
            return p
    # Fall back to the repo this script ships in: <root>/.claude/skills/home-base-setup/scripts
    guess = SKILL_DIR.parents[2]
    if (guess / MANIFEST).is_file():
        return guess
    sys.exit(f"error: no {MANIFEST} found above {here}. Run this from inside the home base repo.")


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"error: {path} is not valid JSON: {e}")


def write_json(path: Path, data, dry: bool, changes: list[str]):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == text:
        return
    changes.append(f"{'would write' if dry else 'wrote'} {path.name if path.parent.name != '.claude' else '.claude/' + path.name}")
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def write_text(path: Path, text: str, root: Path, dry: bool, changes: list[str]):
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == text:
        return
    changes.append(f"{'would write' if dry else 'wrote'} {path.relative_to(root).as_posix()}")
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- validate

def validate(m: dict) -> list[str]:
    errs: list[str] = []
    if not isinstance(m, dict):
        return ["manifest must be a JSON object"]
    org = m.get("org") or {}
    if not org.get("name"):
        errs.append("org.name is required")
    slug = org.get("slug", "")
    if not slug or not NAME_RE.match(slug):
        errs.append("org.slug is required: lowercase letters, digits, '.', '_' or '-'")

    mk_names = set()
    for i, mk in enumerate(m.get("marketplaces", [])):
        where = f"marketplaces[{i}]"
        if not mk.get("name"):
            errs.append(f"{where}.name is required")
        if not mk.get("source"):
            errs.append(f"{where}.source is required (owner/repo, git URL, or path)")
        if mk.get("name") in mk_names:
            errs.append(f"{where}: duplicate marketplace name {mk.get('name')!r}")
        mk_names.add(mk.get("name"))

    for i, pl in enumerate(m.get("plugins", [])):
        where = f"plugins[{i}]"
        if not pl.get("name"):
            errs.append(f"{where}.name is required")
        mk = pl.get("marketplace")
        if not mk:
            errs.append(f"{where}.marketplace is required")
        elif mk not in mk_names and mk != "claude-plugins-official":
            errs.append(f"{where}.marketplace {mk!r} is not listed under marketplaces")

    seen = set()
    for i, s in enumerate(m.get("mcpServers", [])):
        where = f"mcpServers[{i}]"
        name = s.get("name", "")
        if not name or not NAME_RE.match(name):
            errs.append(f"{where}.name is required: lowercase, no spaces")
        if name in seen:
            errs.append(f"{where}: duplicate server name {name!r}")
        seen.add(name)
        t = s.get("transport")
        if t not in VALID_TRANSPORTS:
            errs.append(f"{where}.transport must be one of {sorted(VALID_TRANSPORTS)}")
        if t in ("http", "sse") and not s.get("url"):
            errs.append(f"{where}.url is required for {t}")
        if t == "stdio" and not s.get("command"):
            errs.append(f"{where}.command is required for stdio")
        if s.get("scope", "project") not in VALID_SCOPES:
            errs.append(f"{where}.scope must be 'project' or 'user'")
        for k in ("env", "headers"):
            v = s.get(k, [])
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                errs.append(f"{where}.{k} must be a list of NAMES (strings), never values")
            elif any("=" in x or ":" in x for x in v):
                errs.append(f"{where}.{k} looks like it holds a value; list names only")
        if s.get("transport") in ("http", "sse") and re.search(r"[?&](key|token|api_key|apikey)=", s.get("url", ""), re.I):
            errs.append(f"{where}.url appears to embed a secret; move it to a header or env var")

    for i, c in enumerate(m.get("connectors", [])):
        if not c.get("name"):
            errs.append(f"connectors[{i}].name is required")
    return errs


# ---------------------------------------------------------------- apply

def mcp_entry(s: dict) -> dict:
    t = s["transport"]
    if t in ("http", "sse"):
        e = {"type": t, "url": s["url"]}
        if s.get("headers"):
            # Header values come from each user's environment: ${NAME}.
            e["headers"] = {h: "${" + env_name(h) + "}" for h in s["headers"]}
        return e
    e = {"type": "stdio", "command": s["command"], "args": list(s.get("args", []))}
    if s.get("env"):
        e["env"] = {k: "${" + k + "}" for k in s["env"]}
    return e


def env_name(header: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", header.upper()).strip("_")


def marketplace_source(src: str) -> dict:
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", src):
        return {"source": "github", "repo": src}
    if src.startswith(("http://", "https://", "git@")):
        return {"source": "git", "url": src}
    return {"source": "directory", "path": src}


def tools_block(m: dict) -> str:
    rows = ["| Kind | Name | Scope | Required | What it's for |", "|---|---|---|---|---|"]
    for c in m.get("connectors", []):
        rows.append(f"| claude.ai connector | {c['name']} | user | {yn(c)} | {c.get('notes', '')} |")
    for s in m.get("mcpServers", []):
        rows.append(f"| MCP server ({s['transport']}) | `{s['name']}` | {s.get('scope', 'project')} | {yn(s)} | {s.get('notes', '')} |")
    for mk in m.get("marketplaces", []):
        rows.append(f"| Plugin marketplace | `{mk['name']}` ({mk['source']}) | user | yes | {mk.get('notes', '')} |")
    for p in m.get("plugins", []):
        rows.append(f"| Plugin | `{p['name']}@{p['marketplace']}` | user | {yn(p)} | {p.get('notes', '')} |")
    if len(rows) == 2:
        rows.append("| - | nothing configured yet | - | - | run the home-base-setup skill |")
    return "\n".join([GEN_START, "", *rows, "", GEN_END])


def yn(x: dict) -> str:
    return "yes" if x.get("required", True) else "optional"


def apply(root: Path, m: dict, dry: bool) -> list[str]:
    changes: list[str] = []

    # .mcp.json - project-scope servers only. Keep servers we did not write.
    mcp_path = root / ".mcp.json"
    mcp = load_json(mcp_path, {"mcpServers": {}})
    servers = mcp.setdefault("mcpServers", {})
    for s in m.get("mcpServers", []):
        if s.get("scope", "project") == "project":
            servers[s["name"]] = mcp_entry(s)
    write_json(mcp_path, mcp, dry, changes)

    # .claude/settings.json - marketplaces and enabled plugins. Merge.
    set_path = root / ".claude" / "settings.json"
    st = load_json(set_path, {})
    if m.get("marketplaces"):
        km = st.setdefault("extraKnownMarketplaces", {})
        for mk in m["marketplaces"]:
            km[mk["name"]] = {"source": marketplace_source(mk["source"])}
    if m.get("plugins"):
        ep = st.setdefault("enabledPlugins", {})
        for p in m["plugins"]:
            ep[f"{p['name']}@{p['marketplace']}"] = True
    write_json(set_path, st, dry, changes)

    # CLAUDE.md placeholders.
    org = m["org"]
    cm = root / "CLAUDE.md"
    if cm.exists():
        text = cm.read_text(encoding="utf-8")
        new = (text.replace("{{ORG_NAME}}", org["name"])
                   .replace("{{ORG_SLUG}}", org["slug"])
                   .replace("{{ORG_DESCRIPTION}}", org.get("description", "")))
        write_text(cm, new, root, dry, changes)

    # 00-context/tools.md generated block.
    tp = root / "00-context" / "tools.md"
    text = tp.read_text(encoding="utf-8") if tp.exists() else "# Tools\n\n" + GEN_START + "\n" + GEN_END + "\n"
    block = tools_block(m)
    if GEN_START in text and GEN_END in text:
        text = re.sub(re.escape(GEN_START) + r".*?" + re.escape(GEN_END), lambda _: block, text, flags=re.S)
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    write_text(tp, text, root, dry, changes)
    return changes


# ---------------------------------------------------------------- plan-user

def plan_user(m: dict) -> list[dict]:
    steps = []
    for mk in m.get("marketplaces", []):
        steps.append({"kind": "marketplace", "name": mk["name"],
                      "cmd": ["claude", "plugin", "marketplace", "add", mk["source"]]})
    for p in m.get("plugins", []):
        steps.append({"kind": "plugin", "name": f"{p['name']}@{p['marketplace']}", "required": p.get("required", True),
                      "cmd": ["claude", "plugin", "install", f"{p['name']}@{p['marketplace']}"]})
    for s in m.get("mcpServers", []):
        if s.get("scope", "project") != "user":
            continue
        if s["transport"] in ("http", "sse"):
            cmd = ["claude", "mcp", "add", "--scope", "user", "--transport", s["transport"], s["name"], s["url"]]
            for h in s.get("headers", []):
                cmd += ["--header", f"{h}: <ASK USER>"]
        else:
            cmd = ["claude", "mcp", "add", "--scope", "user"]
            for k in s.get("env", []):
                cmd += ["-e", f"{k}=<ASK USER>"]
            cmd += [s["name"], "--", s["command"], *s.get("args", [])]
        steps.append({"kind": "mcp", "name": s["name"], "required": s.get("required", True),
                      "needs_secrets": bool(s.get("env") or s.get("headers")), "cmd": cmd})
    for c in m.get("connectors", []):
        steps.append({"kind": "connector", "name": c["name"], "required": c.get("required", True),
                      "cmd": None, "instructions": "Connect at claude.ai > Settings > Connectors, then restart Claude Code."})
    return steps


# ---------------------------------------------------------------- personal

def personal(root: Path) -> list[str]:
    out = []
    dest = root / "personal"
    if not SKELETON.is_dir():
        sys.exit(f"error: skeleton missing at {SKELETON}")
    out.append("personal/ exists; filling in missing skeleton files" if dest.exists() else "creating personal/")
    for src in SKELETON.rglob("*"):
        if src.is_file():
            target = dest / src.relative_to(SKELETON)
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)
    if not (dest / ".git").exists():
        run(["git", "init", "-q"], cwd=dest)
        run(["git", "add", "-A"], cwd=dest)
        r = run(["git", "commit", "-q", "-m", "Initialize personal working space"], cwd=dest)
        out.append("initialized git repo with first commit" if r.returncode == 0 else
                   "git init done; first commit failed (set git user.name/user.email, then commit)")
    else:
        out.append("personal/ already a git repo")
    r = run(["git", "remote", "get-url", "origin"], cwd=dest)
    out.append(f"origin: {r.stdout.strip()}" if r.returncode == 0 else "no remote yet (the skill connects one)")
    return out


# ---------------------------------------------------------------- doctor

def run(cmd, cwd=None, timeout=90):
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                              shell=(os.name == "nt" and cmd and cmd[0] == "claude"))
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]} not found")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", "timed out")


MCP_LINE = re.compile(r"^(?P<name>.+?): (?P<target>.+?) - (?P<status>.+)$")


def parse_mcp_list(text: str) -> dict[str, str]:
    """`claude mcp list` -> {name: status-text}."""
    out = {}
    for line in text.splitlines():
        mt = MCP_LINE.match(line.strip())
        if mt:
            out[mt["name"].strip()] = mt["status"].strip()
    return out


def status_ok(s: str) -> bool:
    return "connected" in s.lower() and "not" not in s.lower() and "fail" not in s.lower()


def doctor(root: Path, m: dict) -> dict:
    checks = []

    def add(area, name, ok, detail, required=True, fix=""):
        checks.append({"area": area, "name": name, "ok": ok, "required": required, "detail": detail, "fix": fix})

    errs = validate(m)
    add("manifest", MANIFEST, not errs, "valid" if not errs else "; ".join(errs), fix="run home-base-setup (org mode)")

    for tool, args in (("git", ["--version"]), ("gh", ["--version"]), ("claude", ["--version"])):
        r = run([tool, *args])
        add("tools", tool, r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else "",
            required=tool != "gh", fix=f"install {tool}")

    r = run(["gh", "auth", "status"])
    add("tools", "gh auth", r.returncode == 0, "logged in" if r.returncode == 0 else "not logged in",
        required=False, fix="gh auth login (only needed to create the personal repo on GitHub)")

    # Plugins + marketplaces
    r = run(["claude", "plugin", "marketplace", "list", "--json"])
    have_mk = {x.get("name") for x in (json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip().startswith("[") else [])}
    for mk in m.get("marketplaces", []):
        add("plugins", f"marketplace {mk['name']}", mk["name"] in have_mk, "added" if mk["name"] in have_mk else "missing",
            fix=f"claude plugin marketplace add {mk['source']}")
    r = run(["claude", "plugin", "list", "--json"])
    have_pl = {x.get("id"): x for x in (json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip().startswith("[") else [])}
    for p in m.get("plugins", []):
        pid = f"{p['name']}@{p['marketplace']}"
        x = have_pl.get(pid)
        ok = bool(x and x.get("enabled", True))
        detail = "missing" if not x else (f"v{x.get('version')}" + ("" if x.get("enabled", True) else " (disabled)"))
        add("plugins", pid, ok, detail, required=p.get("required", True), fix=f"claude plugin install {pid}")

    # MCP servers + claude.ai connectors (one `claude mcp list`, run from the repo root
    # so project-scope .mcp.json servers are included).
    wanted = m.get("mcpServers", []) + m.get("connectors", [])
    if wanted:
        r = run(["claude", "mcp", "list"], cwd=root, timeout=180)
        live = parse_mcp_list(r.stdout)
        for s in m.get("mcpServers", []):
            st = live.get(s["name"])
            add("mcp", s["name"], bool(st and status_ok(st)), st or "not configured", required=s.get("required", True),
                fix=("approve it when Claude Code asks, or run /mcp" if s.get("scope", "project") == "project"
                     else "re-run home-base-setup (user mode) for this server"))
        for c in m.get("connectors", []):
            key = next((k for k in live if k.lower() == f"claude.ai {c['name']}".lower()), None)
            st = live.get(key) if key else None
            add("connectors", c["name"], bool(st and status_ok(st)), st or "not connected", required=c.get("required", True),
                fix="claude.ai > Settings > Connectors; then /mcp to authenticate")

    # Personal repo
    p = root / "personal"
    add("personal", "personal/ exists", p.is_dir(), str(p) if p.is_dir() else "missing", fix="home-base-setup (user mode)")
    if p.is_dir():
        r = run(["git", "remote", "get-url", "origin"], cwd=p)
        add("personal", "personal/ has a private remote", r.returncode == 0, r.stdout.strip() or "no origin",
            fix="home-base-setup (user mode), step: connect remote")
    ign = (root / ".gitignore").read_text(encoding="utf-8") if (root / ".gitignore").exists() else ""
    add("personal", "team repo ignores personal/", bool(re.search(r"^/?personal/?$", ign, re.M)), "checked .gitignore",
        fix="add 'personal/' to .gitignore")

    req_fail = [c for c in checks if not c["ok"] and c["required"]]
    opt_fail = [c for c in checks if not c["ok"] and not c["required"]]
    return {"root": str(root), "ok": not req_fail, "required_failures": len(req_fail),
            "optional_failures": len(opt_fail), "checks": checks}


def print_doctor(rep: dict):
    print(f"home base: {rep['root']}")
    area = None
    for c in rep["checks"]:
        if c["area"] != area:
            area = c["area"]
            print(f"\n[{area}]")
        mark = "OK  " if c["ok"] else ("FAIL" if c["required"] else "warn")
        print(f"  {mark} {c['name']}: {c['detail']}")
        if not c["ok"] and c["fix"]:
            print(f"       fix: {c['fix']}")
    print(f"\n{'READY' if rep['ok'] else 'NOT READY'}: {rep['required_failures']} required, {rep['optional_failures']} optional issues")


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    a = sub.add_parser("apply"); a.add_argument("--dry-run", action="store_true")
    sub.add_parser("plan-user")
    sub.add_parser("personal")
    d = sub.add_parser("doctor"); d.add_argument("--json", action="store_true")
    sub.add_parser("touch")
    args = ap.parse_args(argv)

    root = find_root()
    m = load_json(root / MANIFEST, {})

    if args.cmd == "validate":
        errs = validate(m)
        print("\n".join(f"- {e}" for e in errs) if errs else "home-base.json is valid")
        return 1 if errs else 0
    if args.cmd == "apply":
        errs = validate(m)
        if errs:
            print("home-base.json is invalid; fix these first:\n" + "\n".join(f"- {e}" for e in errs))
            return 1
        ch = apply(root, m, args.dry_run)
        print("\n".join(ch) if ch else "nothing to change")
        return 0
    if args.cmd == "plan-user":
        print(json.dumps(plan_user(m), indent=2))
        return 0
    if args.cmd == "personal":
        print("\n".join(personal(root)))
        return 0
    if args.cmd == "doctor":
        rep = doctor(root, m)
        print(json.dumps(rep, indent=2)) if args.json else print_doctor(rep)
        return 0 if rep["ok"] else 1
    if args.cmd == "touch":
        lp = root / "personal" / "home-base.local.json"
        data = load_json(lp, {})
        data["lastChecked"] = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
        lp.parent.mkdir(parents=True, exist_ok=True)
        lp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"lastChecked = {data['lastChecked']}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
