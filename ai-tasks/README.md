# incratec AI Tasks

Four Agent Skills for better tasks. They consist of instructions only and need neither Python nor access to other systems.

| Skill | Purpose | Example |
|---|---|---|
| `understanding-check` | Clarifies a task before work starts. | "Confirm your understanding first and wait for my go." |
| `ten-ideas` | Collects approaches with effort and drawback. | "Give me 10 ideas for solving this." |
| `prompt-builder` | Writes a reusable prompt. | "Build me a prompt for the weekly report." |
| `answer-check` | Checks statements and shows what is not supported. | "Check your answer." |

The instructions are in English. Each skill answers in the language of the person or the transcript and also reacts to German requests.

## Install

Claude Code, Claude Desktop and Cowork:

```
/plugin marketplace add incratec/ai-skills
/plugin install ai-tasks@incratec
```

As a ZIP for Claude, Microsoft 365 Copilot, ChatGPT or Gemini: run `python3 scripts/build_zips.py` in the root folder, see the [README](../README.md).

## Confidential data

The skills have no access of their own to other services. `answer-check` uses the web search of the AI if it is switched on. The search query contains public facts only, and the skill asks first if the text is confidential. The content of a chat goes to the provider of the AI you use. Follow the rules of your organisation before you use personal data or confidential documents.

## License

Apache License 2.0, see [LICENSE](LICENSE).
