---
name: home-base-setup
description: Use when a person is setting up this home base on their machine - "set me up", "set up my workspace", "I'm new here", "get me started", "create my personal repo", or when the doctor shows missing installs or no personal/ repo. Installs the team's plugins, MCP servers and connectors from home-base.json and creates the person's private personal/ repo.
---

# home-base-setup

Sets up one person's machine from `home-base.json`, the list of tools the team uses. The script `scripts/home_base.py` does the exact work; you do the talking and the confirming.

This skill only reads `home-base.json`. Your team's admin maintains it. If someone asks to add, remove or change a team tool, tell them to ask the admin; don't edit `home-base.json`, `.mcp.json` or `.claude/settings.json` yourself.

```bash
HB="python3 .claude/skills/home-base-setup/scripts/home_base.py"   # use `python` on Windows if python3 is missing
```

Run every command from the repo root.

## 1. Preflight

```bash
$HB validate
git --version && claude --version && gh --version
```

- If the script says the home base **hasn't been configured yet**, stop. Tell the person their admin hasn't finished setting it up, and that there's nothing to do until they have.
- If the manifest is invalid, stop and send them to the admin with the error.
- `gh` is optional; without it, step 3 uses manual remote setup.

## 2. Install what the team uses

```bash
$HB plan-user
```

This prints the steps as JSON. Walk them **in order, one at a time**:

- **marketplace** / **plugin**: say what will be installed and run `cmd`. A failed optional plugin is a warning, not a stop.
- **mcp** with `needs_secrets: true`: the command has `<ASK USER>` placeholders. Ask the person for each value, substitute it, run the command, and never echo the secret back or write it to a file. If they don't have it yet, skip it and list it at the end.
- **connector**: tell them to connect it at claude.ai > Settings > Connectors. These can't be installed from here.
- Team MCP servers in `.mcp.json` need no command. Claude Code asks the person to approve them the next time it starts in this folder; tell them to say yes.

## 3. Create their private personal repo

```bash
$HB personal
```

That lays down `personal/` (inbox, projects, notes, research, archive) and makes the first commit. Then connect a **private** remote:

1. Propose the name `<org.slug>-home-base-<username>` (username from `gh api user --jq .login`) and state that it will be **private** under **their own account**. Wait for OK; this is the one confirmation you must never skip. If the company uses an org or a different host (Azure DevOps, GitLab), use what they say.
2. With `gh`: `gh repo create <name> --private --source=personal --remote=origin --push`. Without it: have them create an empty private repo in the web UI, then `git -C personal remote add origin <url> && git -C personal push -u origin HEAD`.
3. Verify: `git -C personal remote -v` shows origin; with `gh`, `gh repo view <name> --json visibility -q .visibility` prints `PRIVATE`.

## 4. Check it

Run the `home-base-doctor` skill. Anything still red goes into the summary with its fix.

## 5. Make it useful today

Offer `home-base-intake`: "Want to spend five minutes telling me what you're working on, so this already knows your projects?"

## Summary to give the person

- What was installed, and what was skipped and why.
- Their personal repo URL.
- Doctor result: READY, or the list of remaining fixes.
- Restart Claude Code so new plugins and MCP servers load.

## Common mistakes

- Writing a token into a file, a note, or the chat summary.
- Creating the personal repo as public, or under the team org without asking.
- Editing the team config (`home-base.json`, `.mcp.json`, `.claude/settings.json`) to fix one person's setup. Those belong to the admin.
- Committing `personal/` into the team repo.
