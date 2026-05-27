#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# SDD Data Engineering Plugin Builder
# =============================================================================
# Packages .cursor/ (source of truth) into plugin/ (distributable plugin).
# Rewrites internal paths from .cursor/ to ${CLAUDE_PLUGIN_ROOT}/ while
# preserving workspace paths (.cursor/sdd/features, reports, archive).
#
# Usage:
#   ./build-plugin.sh           # Build the plugin
#   ./build-plugin.sh --help    # Show this help
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="${SCRIPT_DIR}/.cursor"
PLUGIN_DIR="${SCRIPT_DIR}/plugin"
EXTRAS_DIR="${SCRIPT_DIR}/plugin-extras"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

info()  { printf "${BLUE}[INFO]${NC} %s\n" "$1"; }
ok()    { printf "${GREEN}[OK]${NC} %s\n" "$1"; }
warn()  { printf "${YELLOW}[WARN]${NC} %s\n" "$1"; }
error() { printf "${RED}[ERROR]${NC} %s\n" "$1" >&2; }

cleanup() {
    find "${PLUGIN_DIR:-.}" -name "*.tmp" -type f -delete 2>/dev/null || true
}
trap cleanup EXIT

# ─── Help ────────────────────────────────────────────────────────────────────

if [[ "${1:-}" == "--help" ]] || [[ "${1:-}" == "-h" ]]; then
    cat <<'EOF'
SDD Data Engineering Plugin Builder

Packages .cursor/ (source of truth) into plugin/ (distributable plugin).
Rewrites internal paths to ${CLAUDE_PLUGIN_ROOT}/ and merges plugin-extras/.

Usage:
  ./build-plugin.sh           Build the plugin
  ./build-plugin.sh --help    Show this help

Output: plugin/ directory ready for `claude --plugin-dir ./plugin`
EOF
    exit 0
fi

# ─── Preflight ───────────────────────────────────────────────────────────────

if [[ ! -d "${SOURCE_DIR}" ]]; then
    error ".cursor/ directory not found at ${SOURCE_DIR}"
    exit 1
fi

if [[ ! -f "${PLUGIN_DIR}/.claude-plugin/plugin.json" ]]; then
    error "plugin/.claude-plugin/plugin.json not found. Create the manifest first."
    exit 1
fi

info "Building SDD Data Engineering plugin from .cursor/ ..."

# ─── Step 1: Clean previous build (preserve .claude-plugin/) ─────────────────

info "Cleaning previous build..."
find "${PLUGIN_DIR:?}" -mindepth 1 -maxdepth 1 \
    ! -name '.claude-plugin' \
    ! -name 'README.md' \
    -exec rm -rf {} +

ok "Previous build cleaned"

# ─── Step 2: Copy components ─────────────────────────────────────────────────

info "Copying agents..."
cp -r "${SOURCE_DIR}/agents" "${PLUGIN_DIR}/agents"

info "Copying commands..."
cp -r "${SOURCE_DIR}/commands" "${PLUGIN_DIR}/commands"

if [[ -d "${SOURCE_DIR}/skills" ]]; then
    info "Copying skills..."
    cp -r "${SOURCE_DIR}/skills" "${PLUGIN_DIR}/skills"
else
    warn ".cursor/skills/ not found — creating empty skills dir"
    mkdir -p "${PLUGIN_DIR}/skills"
fi

info "Copying KB domains..."
cp -r "${SOURCE_DIR}/kb" "${PLUGIN_DIR}/kb"

info "Copying SDD templates and architecture..."
mkdir -p "${PLUGIN_DIR}/sdd"
cp -r "${SOURCE_DIR}/sdd/templates" "${PLUGIN_DIR}/sdd/templates"
cp -r "${SOURCE_DIR}/sdd/architecture" "${PLUGIN_DIR}/sdd/architecture"

[[ -f "${SOURCE_DIR}/sdd/_index.md" ]] && cp "${SOURCE_DIR}/sdd/_index.md" "${PLUGIN_DIR}/sdd/"
[[ -f "${SOURCE_DIR}/sdd/README.md" ]] && cp "${SOURCE_DIR}/sdd/README.md" "${PLUGIN_DIR}/sdd/"

ok "All components copied"

# ─── Step 2b: Copy plugin-extras (plugin-only content) ───────────────────────

if [[ -d "${EXTRAS_DIR}" ]]; then
    info "Copying plugin-extras (new skills, hooks, scripts)..."
    if [[ -d "${EXTRAS_DIR}/skills" ]] && ls "${EXTRAS_DIR}/skills/"* >/dev/null 2>&1; then
        cp -r "${EXTRAS_DIR}/skills/"* "${PLUGIN_DIR}/skills/"
    fi
    [[ -d "${EXTRAS_DIR}/hooks" ]] && cp -r "${EXTRAS_DIR}/hooks" "${PLUGIN_DIR}/"
    [[ -d "${EXTRAS_DIR}/scripts" ]] && cp -r "${EXTRAS_DIR}/scripts" "${PLUGIN_DIR}/"
    ok "Plugin-extras copied"
fi

# ─── Step 3: Remove workspace-specific directories ───────────────────────────

info "Removing workspace-specific directories from plugin..."
rm -rf "${PLUGIN_DIR:?}/sdd/features"
rm -rf "${PLUGIN_DIR:?}/sdd/reports"
rm -rf "${PLUGIN_DIR:?}/sdd/archive"

ok "Workspace directories excluded"

# ─── Step 4: Path rewriting ──────────────────────────────────────────────────
#
# REWRITE (plugin-internal references):
#   .cursor/kb/           → ${CLAUDE_PLUGIN_ROOT}/kb/
#   .cursor/agents/       → ${CLAUDE_PLUGIN_ROOT}/agents/
#   .cursor/commands/     → ${CLAUDE_PLUGIN_ROOT}/commands/
#   .cursor/skills/       → ${CLAUDE_PLUGIN_ROOT}/skills/
#   .cursor/sdd/templates/     → ${CLAUDE_PLUGIN_ROOT}/sdd/templates/
#   .cursor/sdd/architecture/  → ${CLAUDE_PLUGIN_ROOT}/sdd/architecture/
#   .cursor/sdd/_index.md      → ${CLAUDE_PLUGIN_ROOT}/sdd/_index.md
#   .cursor/sdd/README.md      → ${CLAUDE_PLUGIN_ROOT}/sdd/README.md
#
# PRESERVE (workspace output paths — must NOT be rewritten):
#   .cursor/sdd/features/  → stays as-is (user's project)
#   .cursor/sdd/reports/   → stays as-is (user's project)
#   .cursor/sdd/archive/   → stays as-is (user's project)
# ─────────────────────────────────────────────────────────────────────────────

info "Rewriting paths in .md, .yaml, and .json files..."

while IFS= read -r -d '' file; do
    tmp="${file}.tmp"
    sed \
        -e 's|\.cursor/kb/|${CLAUDE_PLUGIN_ROOT}/kb/|g' \
        -e 's|\.cursor/agents/|${CLAUDE_PLUGIN_ROOT}/agents/|g' \
        -e 's|\.cursor/commands/|${CLAUDE_PLUGIN_ROOT}/commands/|g' \
        -e 's|\.cursor/skills/|${CLAUDE_PLUGIN_ROOT}/skills/|g' \
        -e 's|\.cursor/sdd/templates/|${CLAUDE_PLUGIN_ROOT}/sdd/templates/|g' \
        -e 's|\.cursor/sdd/architecture/|${CLAUDE_PLUGIN_ROOT}/sdd/architecture/|g' \
        -e 's|\.cursor/sdd/_index\.md|${CLAUDE_PLUGIN_ROOT}/sdd/_index.md|g' \
        -e 's|\.cursor/sdd/README\.md|${CLAUDE_PLUGIN_ROOT}/sdd/README.md|g' \
        "$file" > "$tmp" && mv "$tmp" "$file" || { rm -f "$tmp"; exit 1; }
done < <(find "${PLUGIN_DIR}" \( -name "*.md" -o -name "*.yaml" -o -name "*.yml" -o -name "*.json" \) \
    -type f ! -path "${PLUGIN_DIR}/.claude-plugin/*" -print0)

ok "Paths rewritten"

# ─── Step 5: Rewrite hardcoded absolute paths ────────────────────────────────

info "Rewriting absolute paths..."
while IFS= read -r -d '' file; do
    tmp="${file}.tmp"
    sed \
        -e 's|/[^ ]*\${CLAUDE_PLUGIN_ROOT}/|${CLAUDE_PLUGIN_ROOT}/|g' \
        -e 's|/[^ ]*/\.cursor/skills/|${CLAUDE_PLUGIN_ROOT}/skills/|g' \
        -e 's|cd \.cursor/skills/|cd ${CLAUDE_PLUGIN_ROOT}/skills/|g' \
        "$file" > "$tmp" && mv "$tmp" "$file" || { rm -f "$tmp"; exit 1; }
done < <(find "${PLUGIN_DIR}" -type f \( -name "*.md" -o -name "*.py" -o -name "*.sh" \) \
    ! -path "${PLUGIN_DIR}/.claude-plugin/*" -print0)

ok "Absolute paths rewritten"

# ─── Step 5b: Restore executable permissions ─────────────────────────────────

chmod +x "${PLUGIN_DIR}/scripts/"*.sh 2>/dev/null || true

# ─── Step 6: Verify no stale .cursor/ paths remain ──────────────────────────

info "Verifying path migration..."

_stale_filter() {
    grep -r '\.cursor/' "${PLUGIN_DIR}" \
        --include="*.md" --include="*.yaml" --include="*.yml" \
        | grep -v 'CLAUDE_PLUGIN_ROOT' \
        | grep -v '\.cursor/sdd/features' \
        | grep -v '\.cursor/sdd/reports' \
        | grep -v '\.cursor/sdd/archive' \
        | grep -v '\.cursor/sdd/' \
        | grep -v '\.cursor/storage' \
        | grep -v '\.claude-plugin' \
        | grep -v '\.cursor/settings' \
        | grep -v 'CLAUDE\.md' \
        | grep -v '\.cursor/plans' \
        | grep -v '\.cursor/memory' \
        | grep -v '^[[:space:]]*#' \
        || true
}

STALE_OUTPUT=$(_stale_filter)
STALE_COUNT=$(printf '%s' "${STALE_OUTPUT}" | grep -c '.' || true)

if [[ "${STALE_COUNT}" -gt 0 ]]; then
    warn "${STALE_COUNT} potentially stale .cursor/ references found:"
    printf '%s\n' "${STALE_OUTPUT}" | head -20
    echo ""
    warn "Review the above references — some may be intentional (workspace paths)."
else
    ok "No stale .cursor/ paths found"
fi

# ─── Step 7: Summary ─────────────────────────────────────────────────────────

AGENT_COUNT=$(find "${PLUGIN_DIR}/agents" -name "*.md" -not -name "README.md" -not -name "_template.md" | wc -l | tr -d ' ')
COMMAND_COUNT=$(find "${PLUGIN_DIR}/commands" -name "*.md" -not -name "README.md" | wc -l | tr -d ' ')
SKILL_COUNT=$(find "${PLUGIN_DIR}/skills" -name "SKILL.md" | wc -l | tr -d ' ')
KB_COUNT=$(find "${PLUGIN_DIR}/kb" -maxdepth 1 -type d ! -name "kb" ! -name "_templates" ! -name "shared" | wc -l | tr -d ' ')

echo ""
echo "============================================"
printf "${GREEN}SDD Data Engineering Plugin Build Complete${NC}\n"
echo "============================================"
echo "  Agents:   ${AGENT_COUNT}"
echo "  Commands: ${COMMAND_COUNT}"
echo "  Skills:   ${SKILL_COUNT}"
echo "  KB:       ${KB_COUNT} domains"
echo ""
echo "  Output:   ${PLUGIN_DIR}/"
echo ""
echo "  Test with:"
echo "    claude --plugin-dir ./plugin"
echo ""
echo "  Validate with:"
echo "    claude plugin validate ./plugin"
echo "============================================"
