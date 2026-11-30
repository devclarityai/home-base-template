---
name: home-base-git
description: Use when saving, syncing, committing or pushing home base work - "save my work", "sync", "push my changes", "commit this", "did I push everything", or when either the team repo or personal/ has uncommitted changes.
---

# home-base-git

Two repos live in one folder. Route each change to the right one and confirm before any push.

## 1. Survey both

```bash
git status --short                      # team repo (root)
git -C personal status --short          # personal repo
git -C personal log --oneline @{u}..    # personal commits not yet pushed (ignore the error if no upstream)
```

Report what changed in each, in one short list per repo.

## 2. Personal repo - commit and push freely

Everything under `personal/` is the user's own private work.

```bash
git -C personal pull --ff-only
git -C personal add -A
git -C personal commit -m "<short summary of what changed>"
git -C personal push
```

Confirm once before the first push in a session. If `pull --ff-only` fails, stop and show the user; don't rebase or force.

## 3. Team repo - branch and pull request

Changes at the root (`CLAUDE.md`, `home-base.json`, `00-context/`, `.claude/`, `.mcp.json`) affect everyone.

1. Show the diff summary and confirm the user wants to share it.
2. `git switch -c <short-topic-branch>`; stage only the named files (never `git add -A` here, and never anything under `personal/`).
3. Commit, push the branch, and open a PR (`gh pr create`) or give the user the compare URL. Don't merge it yourself.

## 4. Pull updates

`git pull --ff-only` at the root is always safe: `personal/` is ignored. Do it at the start of a session if the user asks to sync.

## Never

- `git add -f` anything under `personal/` from the root.
- Force-push either repo.
- Commit `.env`, tokens, or `.claude/settings.local.json`.
