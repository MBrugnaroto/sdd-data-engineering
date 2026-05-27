---
name: create-kb
description: Create a complete KB domain from scratch via the kb-creator skill
---

# Create Knowledge Base Command

> Thin wrapper that invokes the `kb-creator` skill to scaffold and register a new KB domain.

## Usage

```
/create-kb <DOMAIN>
```

**Examples**: `/create-kb redis`, `/create-kb pandas`, `/create-kb authentication`

## What Happens

This command is a thin wrapper. It delegates the entire workflow to the `kb-creator` skill, which:

1. **Runs the decision heuristic** (Passo 0) — confirms the request is about declarative knowledge (KB) and not a generator (skill). Routes to `skill-creator` if the intent is to produce an artifact.
2. **Checks scope** against `.cursor/kb/_index.yaml` — avoids duplicating existing domains; suggests adding a concept/pattern to an existing domain when overlap is high.
3. **Scaffolds** `.cursor/kb/{domain}/{index.md, quick-reference.md, concepts/, patterns/}` from `.cursor/kb/_templates/`.
4. **Populates** `index.md`, `quick-reference.md`, and at least 1 concept + 1 pattern through an interview loop.
5. **Validates** limits (quick-reference ≤100 lines, concept ≤150, pattern ≤200) via `scripts/validate_kb.py`.
6. **MCP-validates** the content and records confidence scores via `scripts/mcp_validate.py`.
7. **Registers** the domain in `.cursor/kb/_index.yaml` via `scripts/register_domain.py`.
8. **Quality gate** — final checklist (frontmatter, limits, cross-refs, MCP validated date).

## Invocation

Running `/create-kb <DOMAIN>` invokes the `kb-creator` skill with `domain = <DOMAIN>`.

If `<DOMAIN>` is omitted, the skill will ask for the domain name interactively.

## See Also

- **Skill**: `.cursor/skills/kb-creator/SKILL.md`
- **Decision guide** (KB vs Skill): `.cursor/skills/README.md`
- **Templates**: `.cursor/kb/_templates/`
- **Registry**: `.cursor/kb/_index.yaml`
- **Counterpart skill** (for generators): `.cursor/skills/skill-creator/SKILL.md`
