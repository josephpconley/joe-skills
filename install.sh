#!/usr/bin/env bash
# Install every skill in this repo by symlink (so `git pull` updates every tool).
#
#   ./install.sh                 # user-level install for detected tools
#   ./install.sh --all           # user-level install for all known tools
#   ./install.sh --repo PATH     # project-level install into a repo
#   ./install.sh --copy ...      # copy instead of symlink
#   ./install.sh --uninstall ... # remove the links/copies created above
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$ROOT/skills"
MODE=link ALL=0 REPO="" UNINSTALL=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --all) ALL=1 ;;
    --copy) MODE=copy ;;
    --repo) REPO="$2"; shift ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 1 ;;
  esac
  shift
done

if [[ -n "$REPO" ]]; then
  REPO="$(cd "$REPO" && pwd)"
  TARGETS=(
    "$REPO:$REPO/.agents/skills"
    "$REPO:$REPO/.claude/skills"
    "$REPO:$REPO/.cursor/skills"
  )
else
  TARGETS=(
    "$HOME/.claude:$HOME/.claude/skills"
    "$HOME/.claude-gesture:$HOME/.claude-gesture/skills"
    "$HOME/.claude-ushahidi:$HOME/.claude-ushahidi/skills"
    "$HOME/.cursor:$HOME/.cursor/skills"
    "$HOME/.cursor-work:$HOME/.cursor-work/skills"
    "$HOME/.codex:$HOME/.codex/skills"
    "$HOME/.gemini:$HOME/.gemini/skills"
    "$HOME/.gemini/config:$HOME/.gemini/config/skills"
    "$HOME/.agents:$HOME/.agents/skills"
  )
fi

mapfile -t SKILLS < <(find "$SKILLS_SRC" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort)

for t in "${TARGETS[@]}"; do
  home="${t%%:*}" dir="${t#*:}"
  if [[ $ALL -eq 0 && -z "$REPO" && ! -d "$home" ]]; then
    echo "skip   $dir (tool not detected; use --all)"
    continue
  fi
  for skill in "${SKILLS[@]}"; do
    src="$SKILLS_SRC/$skill"
    dest="$dir/$skill"
    if [[ $UNINSTALL -eq 1 ]]; then
      if [[ -L "$dest" && "$(readlink "$dest")" == "$src" ]]; then
        rm -f "$dest"
        echo "remove $dest"
      elif [[ -d "$dest" && ! -L "$dest" && $MODE == copy ]]; then
        rm -rf "$dest"
        echo "remove $dest"
      fi
      continue
    fi
    mkdir -p "$dir"
    if [[ -e "$dest" || -L "$dest" ]]; then
      if [[ -L "$dest" && "$(readlink "$dest")" == "$src" ]]; then
        echo "ok     $dest"
        continue
      fi
      echo "exists $dest (leave in place, or remove it and rerun)"
      continue
    fi
    if [[ $MODE == link ]]; then ln -s "$src" "$dest"; else cp -R "$src" "$dest"; fi
    echo "${MODE}   $dest"
  done
done
