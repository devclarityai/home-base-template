# personal/ - your private working space

This folder is **your own private git repo**, nested inside the team home base. The team repo (`../`) ignores this entire folder, so nothing here reaches the team. Commit and push freely to your own private remote.

## Git rules

- **Two repos, one tree.** The team repo is at `../`. This `personal/` folder is a different repo with its own remote.
- **Commit from here:** `cd personal && git add -A && git commit -m "..." && git push`, or use the `home-base-git` skill.
- **Never** add this folder's contents to the team repo (`git add -f` from the root is forbidden).

## Spaces

| Folder | For |
|--------|-----|
| `00-inbox/` | Quick capture; file it properly later |
| `10-projects/` | One folder per piece of work (copy `10-projects/_template/`) |
| `20-notes/` | Working and meeting notes (`YYYY-MM-DD-<slug>.md`) |
| `30-research/` | Agent-generated briefs and deep-dives |
| `90-archive/` | Finished or stale work (move whole folders here) |
| `about-me.md` | Your role, focus and working preferences; written by `home-base-intake` |

## Config

`home-base.local.json` holds per-user state, such as `lastChecked` (when `home-base-doctor` last passed). Plain JSON; tools merge into it.
