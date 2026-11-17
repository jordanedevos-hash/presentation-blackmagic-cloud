#!/usr/bin/env bash
# Install the "plan-cinema" skill for Claude Code in every project (~/.claude/skills/plan-cinema),
# pointing at this copy of the tool.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${CLAUDE_HOME:-$HOME/.claude}/skills/plan-cinema"
mkdir -p "$DEST"
sed "s#__BD_PATH__#$HERE#g" "$HERE/.claude/skills/plan-cinema/SKILL.md" > "$DEST/SKILL.md"
echo "Skill installed: $DEST/SKILL.md (tool at $HERE)"
