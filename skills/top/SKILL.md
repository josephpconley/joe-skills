---
name: top
description: Shows the user's top action items for the current project, ranked by priority, from GitHub (review requests, mentions, the state of their own PRs) and the project's issue tracker (Jira, Linear or GitHub Issues). Use when the user types /top or asks "what are my top action items", "what should I work on next", "what's on my plate", or "who is waiting on me". Read-only.
---

# Top action items

These instructions are harness-agnostic: use whatever the current agent has to run commands and call the connected tracker. The GitHub script needs `gh` (logged in) and `jq`.

Answer "what needs me next in this project?" Read only: never comment, transition, approve, merge or mark a notification read while running this skill.

Arguments (optional): a number changes how many items to show (default 10); `all` drops the project scope; anything else is a filter, such as a repo or topic.

## 1. Find the scope and tracker

Run the GitHub script from the project directory:

    bash <this skill's directory>/scripts/gh-queue.sh          # scoped to the project's GitHub owners
    bash <this skill's directory>/scripts/gh-queue.sh --all    # every org

It takes the scope from the git remotes of the current repo, or of the repos directly under the current folder.

Meanwhile, find the tracker. Stop at the first clear answer:

1. What the project says: CLAUDE.md, AGENTS.md or README in the current folder, its parents up to the workspace, or its child repos. Look for a tracker name, site, team or project key.
2. The MCP servers configured for the project (`.mcp.json`, `.cursor/mcp.json`) and the tracker tools available in this session.
3. Ticket keys in the PR titles the script returned (such as `ABC-123`). A key gives the project, but Jira and Linear keys look alike, so it does not say which tracker.
4. No sign of a tracker: use GitHub Issues.

Never query a tracker just because its tools are connected: it may belong to another client. Check that its site, team or project key matches this project. If the right tracker is not connected or needs a login, still give the GitHub results and say which tracker is missing.

## 2. Query the tracker

If two servers reach the same tracker, follow any preference in memory or the project docs. Run the queries in parallel, limited to the project's keys or team when known, and ask only for the fields needed.

**Jira** (get the account ID from the current-user tool first)
- Dated: `assignee = currentUser() AND statusCategory != Done AND due is not EMPTY ORDER BY due ASC, priority DESC`
- Undated: `assignee = currentUser() AND statusCategory != Done AND due is EMPTY AND priority in (Highest, High) ORDER BY priority DESC, updated DESC`
- Mentions: `comment ~ "<account id>" AND updated >= -14d ORDER BY updated DESC`, including the comments. This finds tickets, not comments: read them and keep a ticket only if someone else mentioned the user in the last 14 days and the user has not commented since. Use fields `summary,comment` and a limit of 30. With `atlassian-local` the result is usually too large and gets saved to a file; filter that file with `jq -r --arg name "<display name>" --arg id "<account id>" --arg since <date 14 days ago> -f <this skill's directory>/scripts/jira-mentions.jq <file>`.

**Linear**
- Issues assigned to me that are not completed or canceled: due date, priority, state, and cycle.
- Issues updated in the last 14 days where a comment mentions me and I have not replied. If the tools cannot search comments, check comments on my active issues only and say so.

**GitHub Issues**
- `gh search issues --assignee=@me --state=open` with an `--owner` for each owner in scope. Use milestone due dates and priority labels where they exist. The script already covers mentions.

## 3. Merge and rank

Join a ticket and its PR into one item (match the ticket key in the PR title). Then rank:

1. Overdue, due today, or a real deadline stated in the title within 7 days
2. People blocked on the user: review requests, unanswered mentions, changes requested on their PR; oldest first
3. The user's PRs that are one step from done: approved and ready to merge, failing CI, conflicts, unresolved threads
4. Due in the next 7 days
5. Highest or high priority with no due date, in-progress work first

Use judgment inside a tier, and move an item when the facts call for it: an urgent production or security issue outranks a stale overdue chore. Say why when you do. Skip bot PRs and drafts unless they block something. PRs waiting on other people are not action items; give them one line at the end.

Before listing a mention, read it. An FYI or a thank-you is not an action item.

## 4. Report

Start with one sentence naming the single thing to do first and why. Then a numbered list, most urgent first:

    1. **[KEY or repo#number](url)** short title: why it is here (e.g. "due today", "review asked 2 days ago by @name"). Next: the concrete action.

End with, only where they apply:
- one line on what is waiting on others
- one line counting what was left out ("6 more high-priority tickets without dates")
- any source that failed, was truncated or was not connected. Never present a partial result as the full queue.

Dates are relative to today. Keep the whole answer to one screen.
