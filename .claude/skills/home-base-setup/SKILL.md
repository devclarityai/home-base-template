---
name: home-base-setup
description: Use when setting up this home base - first run in a new copy of the template, "set up home base", "set up my workspace", "here are our MCPs/plugins", someone pasting MCP server config, plugin names or marketplace repos, adding or removing a team tool, or a new teammate getting started. Org mode turns a paste into home-base.json and the team config; user mode installs everything for one person and creates their private personal/ repo.
---

# home-base-setup

One skill, two modes. Both read and write `home-base.json`, the manifest of what the team uses. The script `scripts/home_base.py` does the exact work; you do the talking and the confirming.

```bash
HB="python3 .claude/skills/home-base-setup/scripts/home_base.py"   # use `python` on Windows if python3 is missing
```

Run every command from the repo root.

## Pick the mode

- `home-base.json` has an empty `org.slug`, or the user is pasting tools to add -> **org mode**.
- The manifest is filled in and this person has no `personal/` folder, or the doctor shows missing installs -> **user mode**.
- Unsure: ask: "Are you setting up the team's home base, or setting up your own machine?"

---

## Org mode - from a paste to a team config (once per team, by an admin)

### 1. Ask for the paste

Say: "Paste whatever you have for the tools your team uses: MCP server JSON, `claude mcp add` commands, plugin names, marketplace repos, a list of claude.ai connectors, screenshots of your connectors page. Any format. Leave out secrets; I'll ask for them per person later." Also ask for the org's name and a one-line description of the team.

### 2. Turn it into the manifest

Read `references/manifest-schema.md`, then map the paste into `home-base.json`:

- **claude.ai connectors** (Microsoft 365, Slack, Notion, Atlassian, Google Drive, ...) -> `connectors`. Users connect these themselves on claude.ai; they are not MCP config.
- **MCP servers** -> `mcpServers`. Decide scope:
  - `project` (written to the team's `.mcp.json`) when the server has no per-user secret, or its secret can come from an env var each user sets.
  - `user` (installed on each machine with `claude mcp add --scope user`) when it needs a personal token or a local command path that differs per person.
- **Marketplaces** -> `marketplaces` (`owner/repo`, git URL, or local path). **Plugins** -> `plugins` with `name` and `marketplace`.
- **Secrets:** if the paste contains a token, key, password or `Authorization` value, **do not write it anywhere.** Record only the variable or header name, tell the user it was stripped, and suggest they rotate it if it was pasted from a shared place.
- Anything you can't classify: ask; don't guess.

### 3. Confirm before writing

Show the user a short table (kind, name, scope, required) of what you parsed. Wait for an OK or corrections. Then write `home-base.json` and run:

```bash
$HB validate
$HB apply --dry-run
```

Show the dry-run list, then `$HB apply`. That writes `.mcp.json`, the marketplace and plugin entries in `.claude/settings.json`, the org name into `CLAUDE.md`, and the generated table in `00-context/tools.md`. Re-running is safe; it merges.

### 4. Fill the context stubs (light touch)

Ask three questions and write the answers into `00-context/`. Leave TODO for anything they skip:

1. Where do docs, tickets, code and customer data live? -> `sources.md`
2. Who owns what / who do people ask? -> `people.md`
3. Anything the agent must never do (systems it must not write to, data it must not touch)? -> `tools.md` "How we use them", and add to `permissions.deny` in `.claude/settings.json` if it maps to a tool name.

### 5. Hand off

The team repo now has uncommitted changes. Offer `home-base-git` to commit them on a branch and open a PR. Then go straight into **user mode** for the admin themselves.

---

## User mode - set up one person's machine

### 1. Preflight

```bash
$HB validate
git --version && claude --version && gh --version
```

`gh` is optional; without it, step 3 falls back to manual remote setup. If the manifest is invalid, stop and send them to whoever owns the team repo.

### 2. Install what the team uses

```bash
$HB plan-user
```

This prints the steps as JSON. Walk them **in order, one at a time**:

- **marketplace** / **plugin**: say what will be installed and run `cmd`. A failed optional plugin is a warning, not a stop.
- **mcp** with `needs_secrets: true`: the command has `<ASK USER>` placeholders. Ask the user for each value, substitute it, run the command, and never echo the secret back or write it to a file. If they don't have it yet, skip it and list it at the end.
- **connector**: tell the user to connect it at claude.ai > Settings > Connectors. These can't be installed from here.
- Project-scope servers from `.mcp.json` need no command; Claude Code asks the user to approve them the next time it starts in this folder. Tell them to say yes.

### 3. Create their private personal repo

```bash
$HB personal
```

That lays down `personal/` (inbox, projects, notes, research, archive) and makes the first commit. Then connect a **private** remote:

1. Propose the name `<org.slug>-home-base-<username>` (username from `gh api user --jq .login`) and state that it will be **private** under **their own account**. Wait for OK; this is the one confirmation you must never skip. If their company uses an org or a different host (Azure DevOps, GitLab), use what they say.
2. With `gh`: `gh repo create <name> --private --source=personal --remote=origin --push`. Without it: have them create an empty private repo in the web UI, then `git -C personal remote add origin <url> && git -C personal push -u origin HEAD`.
3. Verify: `git -C personal remote -v` shows origin; with `gh`, `gh repo view <name> --json visibility -q .visibility` prints `PRIVATE`.

### 4. Check it

Run the `home-base-doctor` skill. Anything still red goes into the summary with its fix.

### 5. Make it useful today

Offer `home-base-intake`: "Want to spend five minutes telling me what you're working on, so this already knows your projects?"

## Summary to give the user

- What was installed (and what was skipped, with why).
- Their personal repo URL.
- Doctor result: READY or the list of remaining fixes.
- Restart Claude Code so new plugins and MCP servers load.

## Common mistakes

- Writing a pasted token into `home-base.json`, `.mcp.json`, a note, or the chat summary.
- Making a server `project` scope when it needs a per-person token in its URL or args.
- Creating the personal repo as public, or under the team org without asking.
- Editing `.mcp.json` or `settings.json` by hand instead of changing the manifest and re-running `apply` (the next apply overwrites manifest-owned entries).
- Committing `personal/` into the team repo.
