#!/usr/bin/env bash
# Read-only: prints the user's GitHub queue as JSON.
# Usage: gh-queue.sh [--all]   Env: DAYS=14 (how far back to look for mentions)
set -euo pipefail

since=$(date -d "${DAYS:-14} days ago" +%F 2>/dev/null || date -v-"${DAYS:-14}"d +%F)
me=$(gh api user --jq .login)

owners=()
if [[ "${1:-}" != "--all" ]]; then
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then dirs=("$PWD"); else dirs=("$PWD"/*/); fi
  while read -r o; do [[ -n "$o" ]] && owners+=("$o"); done < <(
    for d in "${dirs[@]}"; do git -C "$d" remote get-url origin 2>/dev/null || true; done |
      sed -nE 's#^(git@|ssh://git@|https://([^@/]*@)?)github\.com[^:/]*[:/]([^/]+)/.*#\3#p' | sort -fu)
  if [[ ${#owners[@]} -eq 0 ]]; then
    echo "No GitHub remotes found under $PWD; run from a project folder or pass --all" >&2; exit 2
  fi
fi
scope=""; for o in ${owners[@]+"${owners[@]}"}; do scope+=" user:$o"; done

query='query($mine:String!,$rev:String!,$men:String!){
  mine: search(query:$mine,type:ISSUE,first:50){ issueCount nodes{ ...on PullRequest{
    url title isDraft updatedAt reviewDecision mergeable reviewRequests(first:1){totalCount}
    commits(last:1){nodes{commit{statusCheckRollup{state}}}}
    reviewThreads(first:100){nodes{isResolved comments(last:1){nodes{author{login}}}}} } } }
  review: search(query:$rev,type:ISSUE,first:50){ issueCount nodes{ ...on PullRequest{
    url title isDraft createdAt updatedAt author{login} reviewDecision
    timelineItems(last:20,itemTypes:[REVIEW_REQUESTED_EVENT]){nodes{...on ReviewRequestedEvent{createdAt requestedReviewer{...on User{login}}}}}
    commits(last:1){nodes{commit{statusCheckRollup{state}}}} } } }
  mentions: search(query:$men,type:ISSUE,first:30){ issueCount nodes{
    ...on PullRequest{ url title updatedAt author{login}
      comments(last:50){nodes{author{login} createdAt body}}
      reviews(last:30){nodes{author{login} createdAt:submittedAt body}} }
    ...on Issue{ url title updatedAt author{login}
      comments(last:50){nodes{author{login} createdAt body}} } } }
}'

gh api graphql -f query="$query" \
  -f mine="is:pr is:open author:@me archived:false sort:updated-desc$scope" \
  -f rev="is:pr is:open review-requested:@me archived:false$scope" \
  -f men="is:open mentions:@me archived:false updated:>=$since sort:updated-desc$scope" |
jq --arg me "$me" --arg since "$since" --arg scope "${scope:- all}" '
  def ci: .commits.nodes[0].commit.statusCheckRollup.state // "NONE";
  .data |
  { me: $me, scope: ($scope | ltrimstr(" ")),
    truncated: [ (.mine, .review, .mentions) | select(.issueCount > (.nodes | length)) | .issueCount ],
    review_requested: [ .review.nodes[] | {url, title, author: .author.login, draft: .isDraft, ci: ci,
      requested_at: ([.timelineItems.nodes[] | select(.requestedReviewer.login? == $me) | .createdAt] | max // .createdAt)} ]
      | sort_by(.requested_at),
    unanswered_mentions: [ .mentions.nodes[] |
      ([.comments.nodes[], (.reviews.nodes // [])[]] | map(select(.createdAt != null)) | sort_by(.createdAt)) as $c |
      ([$c[] | select(.author.login == $me) | .createdAt] | max // "") as $last |
      ([$c[] | select(.author.login != $me and .createdAt > $last and .createdAt >= $since
          and (.body | ascii_downcase | test("@" + ($me | ascii_downcase) + "(?![a-z0-9-])")))] | last) as $m |
      if $m then {url, title, from: $m.author.login, at: $m.createdAt, text: $m.body[0:600]}
      elif $last == "" and .author.login != $me then {url, title, from: .author.login, at: .updatedAt, text: "(mentioned in the description or an inline review comment)"}
      else empty end ] | sort_by(.at),
    my_prs: [ .mine.nodes[] |
      ([.reviewThreads.nodes[] | select((.isResolved | not) and .comments.nodes[0].author.login != $me)] | length) as $open |
      {url, title, updated: .updatedAt, ci: ci, unresolved_threads: $open,
       state: (if .isDraft then "draft"
         elif .reviewDecision == "CHANGES_REQUESTED" then "changes_requested"
         elif .mergeable == "CONFLICTING" then "conflicts"
         elif (ci == "FAILURE" or ci == "ERROR") then "ci_failing"
         elif $open > 0 then "unresolved_threads"
         elif ci == "PENDING" or ci == "EXPECTED" then "ci_running"
         elif .reviewDecision == "APPROVED" then "ready_to_merge"
         elif .reviewRequests.totalCount > 0 then "waiting_for_review"
         elif .reviewDecision == "REVIEW_REQUIRED" then "needs_a_reviewer"
         else "no_review_required" end)} ] }'
