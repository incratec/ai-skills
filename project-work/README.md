# incratec Project Work

Two Agent Skills for project managers. They consist of instructions only.

| Skill | Purpose | Example |
|---|---|---|
| `minutes-from-transcript` | Separates decisions, tasks, information and opinions. | "Write the minutes from this transcript." |
| `project-premortem` | Plays through how a project could fail. | "What could go wrong in this project?" |

The instructions are in English. Each skill answers in the language of the person or the transcript and also reacts to German requests.

## Install

Claude Code, Claude Desktop and Cowork:

```
/plugin marketplace add incratec/ai-skills
/plugin install project-work@incratec
```

As a ZIP for Claude, Microsoft 365 Copilot, ChatGPT or Gemini: run `python3 scripts/build_zips.py` in the root folder, see the [README](../README.md).

## Confidential data

The skills send nothing to other services. The content of a chat goes to the provider of the AI you use. Follow the rules of your organisation before you use personal data or confidential documents.

## License

Apache License 2.0, see [LICENSE](LICENSE).
