# ai-skills

Public Agent Skills and Claude plugins from incratec, built on the open
[Agent Skills format](https://agentskills.io).

## Available plugins

| Plugin | Skills | What it does |
|---|---|---|
| [skill-management](./skill-management) | `chat-review` | Closes a session with one card: what went well and wrong, coaching, measured cost and up to four skill proposals. |

## Install

**As a Claude Code / Claude Desktop / Cowork plugin:**

```
/plugin marketplace add incratec/ai-skills
/plugin install skill-management@incratec
```

**As a plain Agent Skill, on any compatible runtime:**

Copy the skill folder (for example `skill-management/skills/chat-review/`) into the folder
where your agent loads skills. See the plugin's `README.md` for details.

The former plugin `chat-skill-review` is replaced by `skill-management`.

## License

Apache License 2.0. See [LICENSE](./LICENSE).

## Contributing

Every skill in this repository must stay free of real names, paths, identifiers, customer
references and credentials, including in examples and tests.

---

Built by incratec.
