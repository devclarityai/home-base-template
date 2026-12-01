import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / ".claude/skills/home-base-setup/scripts/home_base.py"
sys.path.insert(0, str(SCRIPT.parent))
import home_base as hb  # noqa: E402

SAMPLE = {
    "org": {"name": "Acme GS", "slug": "acme-gs", "description": "Global services."},
    "connectors": [{"name": "Microsoft 365"}],
    "mcpServers": [
        {"name": "docs", "transport": "http", "url": "https://mcp.example.com/mcp"},
        {"name": "tickets", "transport": "http", "url": "https://t.example.com/mcp", "headers": ["Authorization"], "scope": "user"},
        {"name": "warehouse", "transport": "stdio", "command": "npx", "args": ["-y", "wh"], "env": ["WH_TOKEN"], "scope": "user", "required": False},
    ],
    "marketplaces": [{"name": "acme-plugins", "source": "acme/claude-plugins"}],
    "plugins": [{"name": "contract-tools", "marketplace": "acme-plugins"}],
}


class Repo:
    """A throwaway copy of the template."""

    def __enter__(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "hb"
        shutil.copytree(REPO, self.root, ignore=shutil.ignore_patterns(".git", "personal", "__pycache__"))
        return self.root

    def __exit__(self, *a):
        shutil.rmtree(self.tmp, ignore_errors=True)


def run(root, *args):
    return subprocess.run([sys.executable, str(root / SCRIPT.relative_to(REPO)), *args],
                          cwd=root, capture_output=True, text=True)


class ValidateTests(unittest.TestCase):
    def test_sample_is_valid(self):
        self.assertEqual(hb.validate(SAMPLE), [])

    def test_blank_template_is_invalid(self):
        m = json.loads((REPO / "home-base.json").read_text())
        self.assertTrue(any("org.slug" in e for e in hb.validate(m)))

    def test_secret_values_rejected(self):
        m = json.loads(json.dumps(SAMPLE))
        m["mcpServers"][2]["env"] = ["WH_TOKEN=abc123"]
        m["mcpServers"][1]["headers"] = ["Authorization: Bearer xyz"]
        errs = hb.validate(m)
        self.assertTrue(any("env looks like" in e for e in errs))
        self.assertTrue(any("headers looks like" in e for e in errs))

    def test_secret_in_url_rejected(self):
        m = json.loads(json.dumps(SAMPLE))
        m["mcpServers"][0]["url"] = "https://x.example.com/mcp?api_key=abc"
        self.assertTrue(any("embed a secret" in e for e in hb.validate(m)))

    def test_plugin_needs_known_marketplace(self):
        m = json.loads(json.dumps(SAMPLE))
        m["plugins"].append({"name": "x", "marketplace": "nope"})
        self.assertTrue(any("not listed" in e for e in hb.validate(m)))


class NotConfiguredTests(unittest.TestCase):
    def test_blank_template_stops_user_commands(self):
        with Repo() as root:
            for cmd in ("plan-user", "personal"):
                r = run(root, cmd)
                self.assertEqual(r.returncode, 2, cmd)
                self.assertIn("hasn't been configured", r.stdout)
            self.assertFalse((root / "personal").exists())

    def test_no_admin_tooling_in_template(self):
        src = SCRIPT.read_text()
        self.assertNotIn("def apply", src)
        self.assertFalse((REPO / ".claude/skills/home-base-setup/references/manifest-schema.md").exists())
        skill = (REPO / ".claude/skills/home-base-setup/SKILL.md").read_text().lower()
        self.assertNotIn("org mode", skill)


class PlanUserTests(unittest.TestCase):
    def test_plan_has_placeholders_not_secrets(self):
        steps = hb.plan_user(SAMPLE)
        kinds = [s["kind"] for s in steps]
        self.assertEqual(kinds, ["marketplace", "plugin", "mcp", "mcp", "connector"])
        tickets = steps[2]
        self.assertTrue(tickets["needs_secrets"])
        self.assertIn("Authorization: <ASK USER>", tickets["cmd"])
        wh = steps[3]
        self.assertEqual(wh["cmd"][-4:], ["--", "npx", "-y", "wh"])
        self.assertIn("WH_TOKEN=<ASK USER>", wh["cmd"])


class PersonalTests(unittest.TestCase):
    def test_personal_created_and_not_clobbered(self):
        with Repo() as root:
            (root / "home-base.json").write_text(json.dumps(SAMPLE))
            env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
            subprocess.run([sys.executable, str(root / SCRIPT.relative_to(REPO)), "personal"], cwd=root, env=env, check=True, capture_output=True)
            p = root / "personal"
            self.assertTrue((p / "10-projects/_template/overview.md").exists())
            self.assertTrue((p / ".git").exists())
            (p / "CLAUDE.md").write_text("mine")
            subprocess.run([sys.executable, str(root / SCRIPT.relative_to(REPO)), "personal"], cwd=root, env=env, check=True, capture_output=True)
            self.assertEqual((p / "CLAUDE.md").read_text(), "mine")

    def test_team_gitignore_covers_personal(self):
        self.assertRegex((REPO / ".gitignore").read_text(), r"(?m)^personal/$")


class ParseTests(unittest.TestCase):
    def test_parse_mcp_list(self):
        text = ("Checking MCP server health…\n\n"
                "claude.ai Microsoft 365: https://x/mcp - ✔ Connected\n"
                "docs: https://mcp.example.com/mcp (HTTP) - ✗ Failed to connect\n"
                "tickets: https://t - ! Needs authentication\n")
        live = hb.parse_mcp_list(text)
        self.assertTrue(hb.status_ok(live["claude.ai Microsoft 365"]))
        self.assertFalse(hb.status_ok(live["docs"]))
        self.assertFalse(hb.status_ok(live["tickets"]))


if __name__ == "__main__":
    unittest.main()
