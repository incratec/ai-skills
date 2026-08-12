# chat-skill-review

An Agent Skill that audits a finished chat session and turns what actually happened into
reviewable improvement proposals, an exact cost report, and a short self-review. It never
edits or commits anything.

Compatible with the open Agent Skills format ([agentskills.io](https://agentskills.io)),
so it runs on any agent runtime that reads `SKILL.md`.

This skill replaces [`post-session-advisor`](../post-session-advisor) - see
[Relationship to post-session-advisor](#relationship-to-post-session-advisor) below.

## Why

Sessions generate evidence about your tooling that nobody harvests. A skill fired on the
wrong nuance. A skill that should have fired did not. A workflow got typed out by hand for
the fourth time. That evidence evaporates when the session closes, and along with it the
one thing worth knowing most: what could the user have done differently to get a better
result for less.

The obvious fix is an always-on hook that watches every message. In practice that fills a
queue with hundreds of candidates that nobody approves, because the bottleneck was never
detection, it was human review capacity. So this skill runs once, manually, when you ask
for it.

Most runs produce no improvement proposal. That is the design working.

## What it does

Run it at the end of a session. It looks for up to a few independent findings and produces
one proposal card per finding:

| Branch | Condition | Output |
|---|---|---|
| A | A skill ran and had a specific, fixable defect | Improvement Brief |
| B | No skill ran, but an installed one would have fitted | Trigger-Fix Brief |
| C | Neither, but a manual workflow keeps recurring | New-Skill Brief |

Branches B and C additionally require the pattern to appear across at least
`evidence.repeat_threshold` sessions (default 2). With only the current session available,
the finding is emitted marked as unconfirmed rather than presented as fact.

Every run also produces, regardless of whether any branch fired:

- An **exact session cost report** - real token counts and cost from the session's own
  transcript file when the runtime exposes one, with a breakdown of which cost category
  dominates and why. Never a guess, never rounded when a precise figure is available.
- A **self-review**, including one concrete, specific tip for what the user could do
  differently next time - this is usually the single most useful line in the report.

## Install

**Claude Code / Claude Desktop / Cowork, as a plugin:**

```
/plugin marketplace add incratec/ai-skills
/plugin install chat-skill-review@incratec
```

**Any Agent Skills-compatible runtime, as a plain skill:**

Copy the `chat-skill-review/` directory into wherever your agent looks for skills. Common
locations:

```
~/.claude/skills/chat-skill-review/      # user-level, CLI-style agents
.claude/skills/chat-skill-review/        # project-level
```

Other runtimes use their own path or an upload flow, for example Codex's skills directory
or ChatGPT's file upload for a Project. Check your client's documentation for where skills
live.

No required dependencies. `scripts/leak_scan.py` and `scripts/session_metrics.py` use only
the Python standard library and are optional: without a code execution tool, the skill
performs the privacy checks manually and reports cost as "not exposed by this runtime".
`scripts/render_widget.py` is used only when the runtime can render interactive HTML;
otherwise the skill falls back to a Markdown report with identical content.

## Use

Ask for it in plain language at the end of a session:

- "audit this session"
- "review this chat"
- "how much did this session cost"
- "Session auswerten"
- "Chat-Abschluss"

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
| `cost.model_prices` / `cost.pricing_file` | `{}` / `null` | Optional price table; without it, tokens only |
| `cost.jsonl_search_globs` | `[]` | Extra paths to search for the session transcript file |
| `output.language` | `auto` | `auto`, `en` or `de` |
| `output.max_proposal_cards` | `3` | Cap on independent proposal cards per run |
| `output.render_as_widget` | `true` | Prefer an interactive widget when the runtime supports one |

## Privacy

Every output passes a blocking privacy gate before it is shown or forwarded, because briefs
are written to be handed to someone else. Cost figures are exempt; they carry no personal
or client information.

A mechanical pass flags paths, email addresses, identifiers, internal hostnames and
credential-shaped strings. A semantic pass, which no regular expression can do, removes
organisation names, person names, project code names and client references. Findings are
replaced with bracketed placeholders; credential-shaped strings are deleted outright rather
than partially masked, and you are told so you can rotate the credential if it was real.

The skill's own text, examples and tests contain no real names, paths or identifiers.

## Governance routing (optional)

The skill never writes to a repository. If you run a skill-governance service, it can offer
to submit any proposal card there instead of just printing it - each card independently,
with its own explicit consent.

Detection matches available connectors, MCP servers and tools against
`governance.name_patterns` case-insensitively. It is deliberately generic: no product name
is hardcoded, so any compatible service works by adding one line to the config.

Two things it is careful about:

- **Retries.** A service connected moments ago can be missing from a cached tool listing.
  One empty result is not proof, so detection runs more than once.
- **Wording.** If nothing matches, the output says *"no governance service was detected in
  this session"*, never *"you do not have one"*. That distinction matters: the second is a
  claim about your setup that a single check cannot support.

## Pricing

The skill is free and fully functional standalone: it produces the report, you route it.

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
- No auditing of more than one session at a time - see the skill's "Out of scope" section
  for the multi-session and cost-aggregation tools this deliberately leaves to others.

## Limits

The agent writing the report is usually the same agent that ran the session, so the
assessment is self-reported and biased towards charitable readings of its own work. Every
report carries a section stating this, plus what was unavailable during the run. Read it.

## Relationship to post-session-advisor

`chat-skill-review` replaces [`post-session-advisor`](../post-session-advisor) in this
repository. Concretely, it fixes and extends three things:

1. **Cost reporting actually works.** `post-session-advisor` assumed no runtime exposes
   token counts and reported "not exposed by this runtime" as the default. Claude Code and
   Claude Code-based runtimes (including Cowork) do write a per-session transcript with
   token usage; `scripts/session_metrics.py` reads it, so the cost report shows a real,
   exact figure whenever that file is present.
2. **The user-facing tip is explicit.** The old "Suggestions" section aimed loosely at the
   session; this version's Step 5 self-review always names one concrete thing the user
   could do differently next time, and surfaces it as the first thing shown.
3. **More than one independent finding can be reported.** The old skill capped output at
   exactly one brief per run to avoid alert fatigue. That is still the default behaviour,
   but a session that genuinely contains two unrelated defects now gets two small,
   independently accept/declineable proposal cards instead of silently dropping one.

Existing installs of `post-session-advisor` keep working unchanged - it is not deleted or
broken. New installs should use `chat-skill-review` instead.

## License

Apache License 2.0. See [LICENSE](../LICENSE) in the repository root.

## Contributing

Contributions must keep the skill free of real names, paths, identifiers and client
references, including in examples and tests. A published skill's examples travel further
than anything it produces.

---

Built by incratec.
