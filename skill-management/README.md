# incratec Skill Management

A Claude plugin for closing work sessions well. It contains one skill, `chat-review`.

## chat-review

At the end of a session, say "chat review" (or "wrap up this session", "chat abschluss"). Claude reads the whole conversation and shows one card:

- Went well, Went wrong, Better - you, Better - AI
- Measured session cost (never estimated)
- Up to four skill proposals: patch an existing skill, create a new one, or fix a trigger
- A level from 1 to 5, computed by a script
- A 1 to 5 rating, a free-text field and one Send button

The sent card comes back as one message. Claude evaluates it and prepares only the proposals you selected. Every write still needs your approval.

Add `deep` for a root-cause analysis with patch briefs: `chat review deep`.

## Install

Claude Code, Claude Desktop and Cowork:

```
/plugin marketplace add incratec/ai-skills
/plugin install skill-management@incratec
```

As a plain Agent Skill: copy `skills/chat-review/` into the folder where your agent loads skills.

## Requirements

- Python 3 for the scripts in `skills/chat-review/scripts/` (standard library only).
- A widget tool in the host for the card. Without one the skill falls back to a question form or a plain list.

## Configuration

Optional: `.claude/chat-review.json` in the project or `~/.claude/chat-review.json`. Without it nothing is stored and cost is shown as tokens and tool calls. Keys and the price-file format: [references/config.md](skills/chat-review/references/config.md), [references/cost.md](skills/chat-review/references/cost.md).

## Privacy

The skill reads the current conversation and, for cost, the local session transcript. It sends nothing to external services. It stores nothing unless the configuration names a folder; coaching, free text and level are stored only when switched on.

## Tests

```
cd skills/chat-review/scripts && python3 -m unittest
claude plugin eval . --allow-tools "Bash(python3 *)"
```

## License

Apache License 2.0, see [LICENSE](LICENSE).
