# Unanswered Jira mentions from a saved atlassian-local jira_search result.
# jq -r --arg name "<display name>" --arg id "<account id>" --arg since YYYY-MM-DD -f jira-mentions.jq FILE
(.result | fromjson | .issues[]) as $i
| ($i.comments // [] | sort_by(.created)) as $c
| ([$c[] | select(.author.account_id == $id) | .created] | max // "") as $last
| [$c[] | select(.author.account_id != $id and .created > $last and .created >= $since)] as $new
| select(any($new[]; .body | contains("@" + $name)))
| "\($i.key) \($i.summary)\n\($i.browse_url)",
  ($new[] | "  \(.created[0:16]) \(.author.display_name): \(.body[0:700] | gsub("\\s+"; " "))"), ""
