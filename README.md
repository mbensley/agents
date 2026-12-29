# agents

A public repository of custom AI agent skills created and curated for agentic coding assistants (Google Antigravity, Claude Code, and compatible harnesses).

## Installation & Setup

### Antigravity CLI (`agy`)
Symlink all skills or specific skills into your local Antigravity skills directory:

```bash
ln -s "$(pwd)/skills"/* ~/.gemini/antigravity-cli/skills/
```

### Claude Code
Symlink skills to Claude Code's skills configuration directory:

```bash
ln -s "$(pwd)/skills"/* ~/.claude/skills/
```

---

## Skills Catalog

| Skill | Invocation | Description |
| :--- | :--- | :--- |
| [cloud-run-cached-pwa](skills/cloud-run-cached-pwa/SKILL.md) | `cloud-run-cached-pwa` | Transform Cloud Run backends into offline-capable, instantly loading PWAs with a cache-first app shell and 24-hour background revalidation. |
| [sports-calendar-sync](skills/sports-calendar-sync/SKILL.md) | `sports-calendar-sync` | Discover and sync sports schedules (MLB, Premier League, NCAA, NFL, etc.) directly into Google Calendar via OAuth API or RFC 5545 .ics files and 1-click web links. |
| [teach_me](skills/teach_me/SKILL.md) | `teach_me` | Explain a codebase in six modes: Architecture, Convention, Feature Trace, Syntax, Testing and History. |

---

## Adding New Skills

Each skill lives in its own directory under `skills/`:

```
skills/
└── <skill-name>/
    ├── SKILL.md       # Frontmatter (name, description) and instructions
    ├── scripts/        # (Optional) Supporting scripts and tools
    └── references/     # (Optional) Reference docs and prompts
```
