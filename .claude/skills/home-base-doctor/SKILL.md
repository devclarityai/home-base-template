---
name: home-base-doctor
description: Use when checking that a person's home base is set up correctly - "run the doctor", "is my setup right", "is X connected", "check my plugins", a connector or MCP auth error, after home-base-setup, or when onboarding someone and confirming they're ready.
---

# home-base-doctor

Checks this machine against `home-base.json`: tools, plugin marketplaces, plugins, MCP servers, claude.ai connectors, and the private `personal/` repo. Read-only; it fixes nothing on its own.

## Run it

From the repo root:

```bash
python3 .claude/skills/home-base-setup/scripts/home_base.py doctor
```

(`python` on Windows if `python3` is missing. Add `--json` for machine-readable output.) It runs `claude mcp list`, which health-checks every server and can take a minute.

## Read the result

- `OK`: fine. `FAIL`: required and broken. `warn`: optional and missing.
- Each failure prints its `fix:` line. Report failures grouped by area, with that fix, in plain words.
- If it says the home base **hasn't been configured yet**, tell the person their team's admin hasn't finished it; nothing else to check.
- Common causes:
  - **MCP server "Pending approval"**: project-scope server from `.mcp.json` not yet approved. Run `/mcp` in Claude Code, approve it, re-run.
  - **MCP server "Needs authentication"**: run `/mcp`, pick the server, and sign in.
  - **Connector "not connected"**: connect it at claude.ai > Settings > Connectors, restart Claude Code.
  - **Plugin missing right after install**: restart Claude Code; plugins load at startup.
  - **"personal/ has a private remote" fails**: run `home-base-setup`, step 3.

## Offer fixes, don't apply them silently

For each failure, offer the fix and run it only after the user says yes. Anything that needs a secret: ask for it and never echo it back. Re-run the doctor after fixes.

## When everything required passes

```bash
python3 .claude/skills/home-base-setup/scripts/home_base.py touch
```

That stamps `lastChecked` in `personal/home-base.local.json`. Tell the user they're READY.
