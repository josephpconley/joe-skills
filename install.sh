#!/usr/bin/env bash
# Install every skill in this repo by symlink (so `git pull` updates every install).
# The skills themselves are harness-agnostic. This script only places the skill
# folders where a local agent can discover them.
#
#   ./install.sh                 # portable dir, plus skill dirs that already exist
#   ./install.sh --all           # also create the common host skill directories
#   ./install.sh --repo PATH     # project-level install into a repo
#   ./install.sh --dest DIR      # install into one skill directory (repeatable)
#   ./install.sh --copy ...      # copy instead of symlink
#   ./install.sh --uninstall ... # remove the links/copies created above
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$ROOT/skills"
MODE=link ALL=0 REPO="" UNINSTALL=0
DESTS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --all) ALL=1 ;;
    --copy) MODE=copy ;;
    --repo) REPO="$2"; shift ;;
    --dest) DESTS+=("$2"); shift ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 1 ;;
  esac
  shift
done

add_dir() {
  local dir="$1"
  local existing
  for existing in "${SKILL_DIRS[@]+"${SKILL_DIRS[@]}"}"; do
    [[ "$existing" == "$dir" ]] && return
  done
  SKILL_DIRS+=("$dir")
}

maybe_add_existing() {
  local dir="$1"
  if [[ -d "$dir" || $ALL -eq 1 ]]; then
    add_dir "$dir"
  fi
}

SKILL_DIRS=()

if [[ ${#DESTS[@]} -gt 0 ]]; then
  for dest in "${DESTS[@]}"; do
    add_dir "$dest"
  done
elif [[ -n "$REPO" ]]; then
  REPO="$(cd "$REPO" && pwd)"
  add_dir "$REPO/.agents/skills"
  maybe_add_existing "$REPO/.claude/skills"
  maybe_add_existing "$REPO/.cursor/skills"
  maybe_add_existing "$REPO/.gemini/skills"
  maybe_add_existing "$REPO/.codex/skills"
else
  add_dir "$HOME/.agents/skills"
  # Discover skill folders that already exist, including host-specific ones.
  shopt -s nullglob
  for dir in "$HOME"/.[!.]*/skills "$HOME"/.gemini/config/skills \
             "$HOME"/.gemini/antigravity-cli/skills "$HOME"/.config/*/skills; do
    [[ -d "$dir" ]] && add_dir "$dir"
  done
  shopt -u nullglob
  if [[ $ALL -eq 1 ]]; then
    add_dir "$HOME/.claude/skills"
    add_dir "$HOME/.cursor/skills"
    add_dir "$HOME/.gemini/skills"
    add_dir "$HOME/.gemini/config/skills"
    add_dir "$HOME/.codex/skills"
  fi
fi

mapfile -t SKILLS < <(find "$SKILLS_SRC" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort)

for dir in "${SKILL_DIRS[@]}"; do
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
