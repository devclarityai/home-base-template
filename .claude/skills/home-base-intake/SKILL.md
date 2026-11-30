---
name: home-base-intake
description: Use when getting to know what someone is working on so the home base is useful from day one - "intake", "learn what I'm working on", "set up my projects", "here's what I do", right after home-base-setup, or when a person's personal/10-projects/ is empty.
---

# home-base-intake

A short interview (5 to 10 minutes) that turns "what I'm working on" into files the agent can use: `personal/about-me.md` and one folder per active piece of work under `personal/10-projects/`. It also proposes team-level pointers for `00-context/`. Nothing leaves the machine.

## 1. Interview

Ask one question at a time. Accept rough answers; follow up only where an answer is too vague to file.

1. What's your role, and who do you work with most?
2. What are the 2 to 5 things you're actively working on? For each: what does "done" look like, and roughly when?
3. For each one, where does the real material live? (ticket, doc, folder, repo, channel)
4. What do you do every week that you wish took less time?
5. Anything the agent should never do for you, or always check first?

If connected tools are available (see `00-context/tools.md`), offer to look things up instead of making them type, e.g. "Want me to search your recent mail or docs for the contract-review thread?" Read only, and only with their OK.

## 2. Write the files (show before writing)

Show a short outline of what you'll create, then write:

- `personal/about-me.md`: role, collaborators, recurring work, the "never/always" rules from Q5.
- `personal/10-projects/<slug>/overview.md` for each active item, copied from `_template/`: goal, links from Q3, people, and a first log line dated today.
- `personal/00-inbox/<YYYY-MM-DD>-automation-ideas.md`: the Q4 answers, each as a `- [ ]` item.

Follow the conventions in the root `CLAUDE.md` (lowercase hyphenated slugs, ISO dates, append-only logs).

## 3. Propose team context (don't write it)

If answers name systems, owners or workstreams the team context lacks, list the proposed lines for `00-context/sources.md`, `people.md` and `work.md`. Write them only if the user says yes, and remind them that those files are in the team repo, so the change goes through `home-base-git` (branch and PR).

## 4. Prove it works

End with a live demo of what the home base now knows. Ask yourself, out loud, two or three questions it can answer from what was just written plus the connected tools, e.g.:

- "What's the next step on <project>, and where's the latest material?"
- "Which of my projects touches <system>?"
- "What could we automate first, and what would it need?"

Answer each from the files and sources, citing paths. Then offer `home-base-git` to commit `personal/`.
