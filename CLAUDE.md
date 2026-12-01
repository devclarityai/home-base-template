# {{ORG_NAME}} Home Base - Operating Manual

{{ORG_DESCRIPTION}}

This repo is the team's home base for Claude Code. You, the agent, run it on the user's behalf: start work here, pull context from where it actually lives, and leave a durable trail of what was done.

**First run?** If `personal/` doesn't exist, run the `home-base-setup` skill before anything else.

## Two repos in one tree

- **Team repo (this folder):** `CLAUDE.md`, `home-base.json`, `00-context/`, `.claude/`, `.mcp.json`. Shared by everyone. Changes go through a branch and pull request. Confirm before pushing.
- **Personal repo (`personal/`):** each person's own private repo, nested here and ignored by the team repo. Everything a person creates goes here. Commit it from inside `personal/`. **Never** `git add -f` anything under `personal/` from the root.
- To commit, push, or sync either one, use the `home-base-git` skill.

## Folder layout

| Path | Repo | Purpose |
|------|------|---------|
| `home-base.json` | team | The list of the team's MCP servers, claude.ai connectors, plugin marketplaces and plugins. Setup and the doctor read it. Names only, never secrets. Maintained by the team's admin. |
| `00-context/` | team | Pointers to where things live: tools, people, sources of truth. Read this first when asked about anything outside the repo. |
| `.claude/skills/` | team | `home-base-setup`, `home-base-doctor`, `home-base-intake`, `home-base-git`. |
| `.mcp.json`, `.claude/settings.json` | team | The team's MCP servers and plugin settings, maintained by the team's admin. Don't edit them to fix one person's setup. |
| `personal/00-inbox/` | personal | Capture first. Anything you can't confidently file. |
| `personal/10-projects/` | personal | One folder per piece of work. Copy `_template/` to start one. |
| `personal/20-notes/` | personal | Working and meeting notes. |
| `personal/30-research/` | personal | Agent-generated briefs and deep-dives. |
| `personal/90-archive/` | personal | Finished or stale work. Never delete; archive. |

## Where files go

- **A piece of work you own** -> `personal/10-projects/<slug>/` (copy `_template/`, fill in `overview.md`).
- **Meeting or working note** -> `personal/20-notes/YYYY-MM-DD-<slug>.md`.
- **Research output** -> `personal/30-research/YYYY-MM-DD-<slug>.md`.
- **New or changed pointer to a team resource** -> the matching file in `00-context/` (team repo: branch and PR).
- **Unsure** -> `personal/00-inbox/`.
- **Never:** loose work files at the repo root; secrets anywhere in either repo.

## When asked about...

- **"What am I working on?" / "What's going on with X?"** -> search `personal/10-projects/`, `personal/20-notes/`, `personal/30-research/` first, then the sources listed in `00-context/sources.md`.
- **Where something lives or who owns it** -> `00-context/`.
- **Is my setup working? / a tool or connector error** -> `home-base-doctor`.
- **I'm new here / set me up** -> `home-base-setup`, then `home-base-intake`.
- **Add or change a team tool** -> that's the team's admin; don't edit `home-base.json`, `.mcp.json` or `.claude/settings.json`.

If a `00-context/` file still has a TODO for what you need, say so. Don't guess at links, channels or owners.

## Conventions

- File names: lowercase, hyphenated. Dates are `YYYY-MM-DD`.
- Markdown checklists for tasks: `- [ ]` / `- [x]`.
- Append, don't overwrite: project and note files grow; corrections go in new dated entries.
- **Confirm before outward-facing actions:** sending messages, writing to shared systems, pushing code, creating repos.
- **Check live sources before claiming status.** When a note here disagrees with the system of record, the system of record wins.
