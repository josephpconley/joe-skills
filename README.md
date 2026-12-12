# joe-skills

Agent Skills for planning work and explaining codebases. Each skill is a folder with a `SKILL.md` entry point, following the open [Agent Skills](https://agentskills.io) layout.

## Skills

| Skill | What it does |
|---|---|
| [`master-plan`](skills/master-plan/SKILL.md) | Turns a Jira or Linear ticket (or a chat request) into conflict-free work packages with per-wave test gates for parallel agents. |
| [`explain-codebase`](skills/explain-codebase/SKILL.md) | Writes a self-contained HTML guide for one or more repositories: background, architecture, walkthrough, and an interactive quiz. |
| [`explain-codebase-gdoc`](skills/explain-codebase-gdoc/SKILL.md) | Same kind of codebase guide, published as a Google Doc with a separate quiz answer key. |

## Layout

```
skills/
├── master-plan/
│   ├── SKILL.md
│   ├── references/
│   └── scripts/
├── explain-codebase/
│   └── SKILL.md
└── explain-codebase-gdoc/
    └── SKILL.md
```

`master-plan` scripts use the Python standard library only. Ticket credentials stay in environment variables (`JIRA_API_TOKEN`, `JIRA_PAT`, `LINEAR_API_KEY`); never commit them.

## Install

Symlink the skills into the agent skill directories on this machine:

```bash
./install.sh            # detected tools only
./install.sh --all      # every known location
./install.sh --repo ~/code/my-service
./install.sh --uninstall
```

User-level locations:

| Tool | Location |
|---|---|
| Claude Code | `~/.claude/skills/<skill>` |
| Cursor | `~/.cursor/skills/<skill>` |
| OpenAI Codex CLI | `~/.codex/skills/<skill>` |
| Gemini CLI | `~/.gemini/skills/<skill>` |
| Antigravity | `~/.gemini/config/skills/<skill>` |
| Generic Agent Skills | `~/.agents/skills/<skill>` |

Symlinks mean `git pull` in this repo updates every tool at once. Pass `--copy` to copy instead of linking.

If a skill is already installed from another path, `install.sh` leaves that existing install in place and prints `exists`.

## Usage

Ask in natural language, or name the skill:

> Plan ENG-42 across `api/` and `web/` for 4 parallel agents.

> Explain this codebase as an HTML guide.

> Write a Google Doc walkthrough of these repositories.
