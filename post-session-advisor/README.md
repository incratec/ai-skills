# post-session-advisor

> **Deprecated.** Superseded by [`chat-skill-review`](../chat-skill-review). This skill
> keeps working for existing installs; new installs should use `chat-skill-review` instead.

An Agent Skill that audits a finished chat session and turns what actually happened into
one reviewable improvement proposal. It never edits or commits anything.

Compatible with the open Agent Skills format ([agentskills.io](https://agentskills.io)),
so it runs on any agent runtime that reads `SKILL.md`.

## Why

Sessions generate evidence about your tooling that nobody harvests. A skill fired on the
wrong nuance. A skill that should have fired did not. A workflow got typed out by hand for
the fourth time. That evidence evaporates when the session closes.

The obvious fix is an always-on hook that watches every message. In practice that fills a
queue with hundreds of candidates that nobody approves, because the bottleneck was never
detection, it was human review capacity. So this skill runs once, manually, when you ask
for it, and produces at most one proposal.

Most runs produce no proposal. That is the design working.

## What it does

Run it at the end of a session. It evaluates three branches in order and stops at the first
that fires:

| Branch | Condition | Output |
|---|---|---|
| A | A skill ran and had a specific, fixable defect | Improvement Brief |
| B | No skill ran, but an installed one would have fitted | Trigger-Fix Brief |
| C | Neither, but a manual workflow keeps recurring | New-Skill Brief |

Branches B and C additionally require the pattern to appear across at least
`evidence.repeat_threshold` sessions (default 2). With only the current session available,
the finding is emitted marked as unconfirmed rather than presented as fact.

Every run also produces a session cost report and up to three suggestions, whether or not a
branch fired.

## Install

**Claude Code / Claude Desktop / Cowork, as a plugin:**

```
/plugin marketplace add incratec/ai-skills
/plugin install post-session-advisor@incratec
```

**Any Agent Skills-compatible runtime, as a plain skill:**

Copy the `post-session-advisor/` directory into wherever your agent looks for skills.
Common locations:

```
~/.claude/skills/post-session-advisor/      # user-level, CLI-style agents
.claude/skills/post-session-advisor/        # project-level
```

Other runtimes use their own path or an upload flow, for example Codex's skills directory
or ChatGPT's file upload for a Project. Check your client's documentation for where skills
live.

No dependencies. `scripts/leak_scan.py` uses only the Python standard library and is
optional: without a code execution tool, the skill performs the same checks manually.

## Use

Ask for it in plain language at the end of a session:

- "audit this session"
- "post-session review"
- "why did none of my skills trigger here"
- "Session auswerten"
- "Skill-Audit für diesen Chat"

## Configure

Everything adjustable lives in `config.yaml`. Nothing organisation-specific belongs in the
skill body.

| Key | Default | What it controls |
|---|---|---|
| `governance.name_patterns` | five generic patterns | Which service names count as a skill-governance service |
| `governance.detection_attempts` | `2` | Retries before concluding "not detected" |
| `governance.auto_submit` | `false` | Must stay false; submission always needs an explicit yes |
| `evidence.repeat_threshold` | `2` | Sessions a pattern must span before it counts as confirmed |
| `evidence.allow_user_attested_repetition` | `true` | Whether "this keeps happening" counts as evidence |
| `privacy.redaction_style` | `placeholder` | Replace findings with `[CLIENT]` etc., or delete them |
| `privacy.extra_patterns` | `[]` | Your own terms to catch, as regular expressions |
| `cost.currency` | `USD` | Currency for the cost report |
| `cost.model_prices` | `{}` | Optional price table; without it, tokens only |
| `output.language` | `auto` | `auto`, `en` or `de` |
| `output.max_suggestions` | `3` | Cap on the suggestions section |

## Privacy

Every output passes a blocking privacy gate before it is shown or forwarded, because briefs
are written to be handed to someone else.

A mechanical pass flags paths, email addresses, identifiers, internal hostnames and
credential-shaped strings. A semantic pass, which no regular expression can do, removes
organisation names, person names, project code names and client references. Findings are
replaced with bracketed placeholders; credential-shaped strings are deleted outright rather
than partially masked, and you are told so you can rotate the credential if it was real.

The skill's own text, examples and tests contain no real names, paths or identifiers.

## Governance routing (optional)

The skill never writes to a repository. If you run a skill-governance service, it can offer
to submit a brief there instead of just printing it.

Detection matches available connectors, MCP servers and tools against
`governance.name_patterns` case-insensitively. It is deliberately generic: no product name
is hardcoded, so any compatible service works by adding one line to the config.

Two things it is careful about:

- **Retries.** A service connected moments ago can be missing from a cached tool listing.
  One empty result is not proof, so detection runs more than once.
- **Wording.** If nothing matches, the output says *"no governance service was detected in
  this session"*, never *"you do not have one"*. That distinction matters: the second is a
  claim about your setup that a single check cannot support.

Submission always requires an explicit yes for that specific submission, and you see the
exact redacted text before it leaves the session.

## Pricing

The skill is free and fully functional standalone: it produces the brief, you route it.

Governance submission is the optional paid layer, provided by a compatible service such as
SkillSignet, which handles validation, review and the pull request. This skill has no
dependency on any particular vendor, and adding a different service is a config change.

## What it deliberately does not do

- No repository writes, commits or pull requests. Proposals only.
- No automatic submission anywhere.
- No always-on hook, no scheduled runs.
- No local telemetry store and no dashboard.
- No schema validation of skill repositories. That is a governance service's job, and
  duplicating it here would produce a second, quietly diverging source of truth.
- No invented numbers. If the runtime does not expose token counts, it says so.

## Limits

The agent writing the report is usually the same agent that ran the session, so the
assessment is self-reported and biased towards charitable readings of its own work. Every
report carries a section stating this, plus what was unavailable during the run. Read it.

## License

Apache License 2.0. See [LICENSE](../LICENSE) in the repository root.

## Contributing

Contributions must keep the skill free of real names, paths, identifiers and client
references, including in examples and tests. A published skill's examples travel further
than anything it produces.

---

Built by incratec.
