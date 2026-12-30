# joe-skills

Harness-agnostic Agent Skills for planning work, de-risking it early, finding what needs you next, and explaining codebases. Each skill is a folder with a `SKILL.md` entry point, following the open [Agent Skills](https://agentskills.io) layout. The skills describe capabilities (read files, search, run commands, call a connected ticket or document tool) and do not depend on a particular agent product.

## Skills

| Skill | What it does |
|---|---|
| [`master-plan`](skills/master-plan/SKILL.md) | Turns a Jira or Linear ticket (or a chat request) into conflict-free work packages with per-wave test gates for parallel agents. |
| [`explain-codebase`](skills/explain-codebase/SKILL.md) | Writes a self-contained HTML guide for one or more repositories: background, architecture, walkthrough, and an interactive quiz. |
| [`explain-codebase-gdoc`](skills/explain-codebase-gdoc/SKILL.md) | Same kind of codebase guide, published as a Google Doc with a separate quiz answer key. |
| [`shift-left`](skills/shift-left/SKILL.md) | Reviews a plan, design or proposal for its riskiest assumptions and "later" work, and lists cheap checks to do now. Ends with a "Shift-left moves" section. |
| [`top`](skills/top/SKILL.md) | Ranks your top action items for the current project from GitHub (reviews, mentions, your PRs) and its tracker (Jira, Linear, or GitHub Issues). Read-only. |

## Layout

```
skills/
├── master-plan/
│   ├── SKILL.md
│   ├── references/
│   └── scripts/
├── explain-codebase/
│   └── SKILL.md
├── explain-codebase-gdoc/
│   └── SKILL.md
├── shift-left/
│   └── SKILL.md
└── top/
    ├── SKILL.md
    └── scripts/
```

`master-plan` scripts use the Python standard library only. Ticket credentials stay in environment variables (`JIRA_API_TOKEN`, `JIRA_PAT`, `LINEAR_API_KEY`); never commit them.

`top` needs `jq` and a logged-in GitHub CLI (`gh`). It reaches Jira or Linear through whatever connector the agent has.

## Install

Any harness that can load a `SKILL.md` folder can use these skills. Point the harness at `skills/<name>/`, or run the installer:

```bash
./install.sh                 # portable location, plus skill dirs that already exist
./install.sh --all           # also create the common host skill directories
./install.sh --repo ~/code/my-service
./install.sh --dest ~/.claude/skills
./install.sh --uninstall
```

Default user install writes to the portable Agent Skills location `~/.agents/skills/<skill>`. It also links into any skill directory that already exists on the machine, such as a host-specific `skills/` folder. `--all` creates the common host directories even if they are missing.

Project install (`--repo`) writes to `.agents/skills/<skill>` and to any host skill directory that already exists in that repo.

| Scope | Portable path | Common host paths |
|---|---|---|
| User | `~/.agents/skills/<skill>` | `~/.claude/skills`, `~/.cursor/skills`, `~/.gemini/skills`, `~/.gemini/config/skills`, `~/.codex/skills` |
| Project | `.agents/skills/<skill>` | `.claude/skills`, `.cursor/skills`, `.gemini/skills` |

Symlinks mean `git pull` in this repo updates every install at once. Pass `--copy` to copy instead of linking. Use `--dest DIR` for any other skill folder.

If a skill is already installed from another path, `install.sh` leaves that existing install in place and prints `exists`.

## Usage

Ask in natural language, or name the skill:

> Plan ENG-42 across `api/` and `web/` for 4 parallel agents.

> Explain this codebase as an HTML guide.

> Write a Google Doc walkthrough of these repositories.

> What are my top action items?

> Shift left on this migration plan.
