# Home Base

Your team's home base for Claude Code: a shared repo that knows the team's tools and where things live, with a private workspace inside it for each person.

## What's in it

```
CLAUDE.md                    the agent's operating manual: where things go, where to look first
home-base.json               the team's connectors, MCP servers, plugin marketplaces and plugins (names only, no secrets)
00-context/                  pointers to tools, sources of truth, people, current work
.claude/skills/
  home-base-setup/           sets up your machine: installs the team's tools, creates your private personal/ repo
  home-base-doctor/          checks that everything on the list is installed and connected
  home-base-intake/          a 5-minute interview, so it knows your work from day one
  home-base-git/             saves the team repo and your personal/ repo without mixing them
personal/                    (created on your machine, ignored here) your own private repo
```

## Get set up

1. Clone this repo, `cd` into it, and start `claude`.
2. Say **"set me up"**. It installs the team's plugins and servers, asks for any personal tokens, and creates your private `personal/` repo.
3. Say **"run the doctor"** until it says READY.
4. Say **"intake"** and tell it what you're working on.

The team's tool list is maintained by your admin. To add or change a team tool, ask them.

## Requirements

Git, Claude Code, Python 3.9+ (standard library only). The GitHub CLI (`gh`) is optional and makes creating your private repo one step.

## Tests

```bash
python3 -m unittest discover -s tests
```
