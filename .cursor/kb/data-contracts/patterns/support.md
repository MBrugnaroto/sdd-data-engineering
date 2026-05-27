# Support & Communication Channels

> **Purpose**: The `support[]` block — tool vocabulary (`email`, `slack`, `teams`, `ticket`, …), per-channel field rules, and the Localiza base channel every contract must carry.
> **MCP Validated**: 2026-04-21

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/support-communication-channels/

## When to Use

- Authoring a new contract (every Localiza contract needs at least one support channel)
- Adding squad-specific channels, announcements, or email support
- Choosing the correct `tool` and `scope` for a given channel

## Fields (Localiza convention — `tool` and `description` required)

| Field | Required by ODCS | Required by Localiza | Description |
|-------|------------------|----------------------|-------------|
| `channel` | Yes | Yes | Channel identifier / name |
| `tool` | No | **Yes** | `email`, `slack`, `teams`, `discord`, `ticket`, `googlechat`, `other` |
| `description` | No | **Yes** | Human-readable description of the channel |
| `id` | No | No | Identifier for the block (useful for references) |
| `url` | No | No | Access URL (`https://`, `mailto:`, …) |
| `scope` | No | No | `interactive`, `announcements`, `issues`, `notifications` |
| `invitationUrl` | No | No | Invite URL |

## Default — every Localiza contract carries this channel

```yaml
support:
  - id: general_support
    channel: data-contract-support
    tool: teams
    description: "General Data Contracts support channel."
    scope: interactive
```

## Implementation — common additional channels

### Squad channel (optional but recommended)

```yaml
  - id: squad_channel
    channel: ll-ds-sp-hal
    tool: teams
    description: "Squad HAL internal discussions."
    scope: interactive
```

### Announcements

```yaml
  - id: announcements
    channel: data-contracts-announcements
    tool: teams
    scope: announcements
    description: "Contract change announcements."
```

### Email

```yaml
  - id: email_support
    channel: data-contract-support
    tool: email
    description: "Email fallback for contract questions."
    url: mailto:data-contract-support@localiza.com
```

## `tool` Vocabulary

| Tool | Notes |
|------|-------|
| `teams` | Localiza default |
| `email` | Use `mailto:` in `url` |
| `slack` | — |
| `ticket` | For Jira / ServiceNow |
| `discord`, `googlechat`, `other` | Rare |

## `scope` Vocabulary

| Scope | When to use |
|-------|-------------|
| `interactive` | Humans respond in near-real-time |
| `announcements` | One-way broadcast of changes |
| `issues` | Bug / incident intake |
| `notifications` | Automated alerts (pipeline failures, SLA breaches) |

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| Minimum channel count | 1 (Localiza base) | Every contract must carry `data-contract-support` |
| Default `tool` | `teams` | Only override when the squad explicitly prefers another tool |

## Example — full `support[]` block

```yaml
support:
  - id: general_support
    channel: data-contract-support
    tool: teams
    description: "General Data Contracts support channel."
    scope: interactive

  - id: squad_channel
    channel: ll-ds-sp-hal
    tool: teams
    description: "Squad HAL internal discussions."
    scope: interactive

  - id: announcements
    channel: data-contracts-announcements
    tool: teams
    scope: announcements
    description: "Contract change announcements."
```

## See Also

- [team-and-ownership.md](team-and-ownership.md) — owners who monitor the support channels
- [../concepts/sla-section.md](../concepts/sla-section.md) — `timeToNotify` and `timeToRepair` pair with support channels
