# ai-skills

Public Agent Skills and Claude plugins from incratec, built on the open
[Agent Skills format](https://agentskills.io).

## Available skills

| Skill | What it does |
|---|---|
| [post-session-advisor](./post-session-advisor) | Audits a finished chat session and turns what happened into one reviewable skill improvement proposal, plus a session cost report. |

## Install

**As a Claude Code / Claude Desktop / Cowork plugin:**

```
/plugin marketplace add incratec/ai-skills
/plugin install post-session-advisor@incratec
```

**As a plain Agent Skill, on any compatible runtime:**

Copy the relevant skill folder (for example `post-session-advisor/`) into wherever your
agent looks for skills. See the skill's own `README.md` for exact paths.

## License

Apache License 2.0. See [LICENSE](./LICENSE).

## Contributing

Every skill in this repository must stay free of real names, paths, identifiers, customer
references and credentials, including in examples and tests.

---

Built by incratec.
