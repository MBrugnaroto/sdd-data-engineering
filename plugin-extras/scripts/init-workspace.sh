#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# SDD Data Engineering Workspace Initializer
# =============================================================================
# Creates SDD workspace directories in the user's project if they don't exist.
# Runs on SessionStart — idempotent, silent on success.
# =============================================================================

if [[ -d ".git" ]] || [[ -f "CLAUDE.md" ]] || [[ -d ".cursor" ]]; then
    mkdir -p .cursor/sdd/features || true
    mkdir -p .cursor/sdd/reports  || true
    mkdir -p .cursor/sdd/archive  || true
fi
