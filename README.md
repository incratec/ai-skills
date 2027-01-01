# ai-skills

Public Agent Skills and Claude plugins from incratec, built on the open
[Agent Skills format](https://agentskills.io).

## Available plugins

| Plugin | Skills | What it does |
|---|---|---|
| [skill-management](./skill-management) | `chat-review` | Closes a session with one card: what went well and wrong, coaching, measured cost and up to four skill proposals. |
| [ai-tasks](./ai-tasks) | `understanding-check`, `ten-ideas`, `prompt-builder`, `answer-check` | Clarifies a task before work starts, collects options, writes prompts and checks answers. |
| [project-work](./project-work) | `minutes-from-transcript`, `project-premortem` | Meeting minutes from a transcript and a pre-mortem for projects. |

## Install

**As a plugin in Claude Code:**

```
/plugin marketplace add incratec/ai-skills
/plugin install skill-management@incratec
/plugin install ai-tasks@incratec
/plugin install project-work@incratec
```

In Claude Desktop, add the marketplace `incratec/ai-skills` under "Plugins" and select the plugin there.

**As a plain Agent Skill, on any compatible runtime:**

Copy the skill folder (for example `ai-tasks/skills/ten-ideas/`) into the folder
where your agent loads skills. See the plugin's `README.md` for details.

**As a ZIP for Claude, Microsoft 365 Copilot, ChatGPT or Gemini:**

```
python3 scripts/build_zips.py
```

The script writes two files per skill to `dist/`: `<skill>-claude.zip` holds the skill folder,
`<skill>-copilot-chatgpt-gemini.zip` holds `SKILL.md` at the top level. Both contain the license. `chat-review` is built for Claude only. The second
file of `understanding-check` and `minutes-from-transcript` was uploaded and run in Microsoft 365 Copilot, ChatGPT
and Gemini on 1 January 2027, with builds made before the last wording changes. Name the skill in the
request ("Use the skill ten-ideas: ..."), since ChatGPT and Gemini do not always select it on their own. Instructions per platform: [Claude](https://support.claude.com/en/articles/12512180),
[Microsoft 365 Copilot](https://support.microsoft.com/en-us/microsoft-365-copilot/create-edit-skills-copilot),
[ChatGPT](https://help.openai.com/en/articles/20001066-skills), [Gemini](https://support.google.com/gemini/answer/17094296).

The former plugin `chat-skill-review` is replaced by `skill-management`.

## License

Apache License 2.0. See [LICENSE](./LICENSE).

## Contributing

Every skill in this repository must stay free of real names, paths, identifiers, customer
references and credentials, including in examples and tests.

---

Built by incratec.
