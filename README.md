# Home Base template

A starting repo for a team that works in Claude Code: a shared home base that knows the team's tools and where things live, plus a private workspace for each person.

## What's in it

```
CLAUDE.md                    the agent's operating manual (router: layout, where files go, conventions)
home-base.json               the manifest: connectors, MCP servers, plugin marketplaces, plugins (names only, no secrets)
00-context/                  pointers to tools, sources of truth, people, current work
.claude/skills/
  home-base-setup/           paste in your tools -> config (org mode); install + private repo for one person (user mode)
  home-base-doctor/          is this person set up right? checks every manifest entry installs and connects
  home-base-intake/          5-minute interview -> project folders, so it knows your work from day one
  home-base-git/             save and sync the team repo and personal/ without mixing them
personal/                    (created per person, ignored here) each person's own private repo
```

## Set up a new team (an admin, once)

1. Click **Use this template** on GitHub, or copy the folder into a new repo on your own host.
2. Clone it, `cd` into it, and start `claude`.
3. Say **"set up home base"** and paste your MCP servers, plugins, marketplaces and claude.ai connectors in any format. Leave out secrets.
4. Review the table it shows you, then let it write the config and open a PR.

## Set up a person (everyone, once per machine)

1. Clone the team's home base repo, `cd` into it, start `claude`.
2. Say **"set me up"**. It installs the team's plugins and servers, asks for any personal tokens, and creates your private `personal/` repo.
3. Say **"run the doctor"** until it says READY, then **"intake"** to tell it what you're working on.

## Requirements

Git, Claude Code, Python 3.9+ (standard library only). The GitHub CLI (`gh`) is optional and makes creating the private personal repo one step.

## Tests

```bash
python3 -m unittest discover -s tests
```
