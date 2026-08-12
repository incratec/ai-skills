---
name: chat-skill-review
description: Audits a finished chat session and turns what actually happened into concrete, reviewable skill improvement proposals, plus an exact session cost report and a short self-review. Use it when the user says "audit this session", "review this chat", "post-session review", "session review", "what could I improve about my skills", "how much did this cost", "Session auswerten", "Chat-Abschluss", or asks why a skill did not trigger when it should have. Produces up to a few independent proposal cards (improve an existing skill, fix a skill trigger, or draft a new skill), a cost report with exact figures when the runtime exposes them, and one concrete tip for what the user could do differently next time. Always offer it when a user wants to learn from a session that just ended. Do not use it mid-task to plan work, to write or commit skill files, or to validate a skill repository, because it only produces proposals and never writes anywhere. Not for auditing multiple sessions or multiple days at once.
compatibility: Runs on any agent runtime that can read its own session transcript. Optional extras, each of which the skill degrades gracefully without: a code execution tool for scripts/session_metrics.py and scripts/leak_scan.py, an interactive HTML or widget rendering tool for scripts/render_widget.py, a connector or MCP registry for governance-service detection, and a prior-session search tool for repetition evidence.
metadata:
  version: 0.1.0
  status: draft
  supersedes: post-session-advisor
---

# Chat Skill Review

Turn one finished session into a short, honest debrief: what it cost, what the tooling
got wrong, what the user could do differently, and - only when something concrete
surfaced - one or more reviewable improvement proposals. Not a monitor, not a linter,
not a committer. A single manual pass that a human reads in under a minute.

This skill consolidates what used to be three separate habits - a cost and self-critique
debrief, a single-session root-cause analysis, and a governance-aware proposal writer -
into one pass over one data source: the session itself. Keeping them separate meant
parsing the same transcript twice and showing the user two different "what went wrong"
sections. There is exactly one here.

The value is in restraint. An advisor that reports something every time trains the user
to ignore it. Most sessions produce no proposal card, and that is the correct outcome.

## Out of scope

This skill looks at exactly one session. It is deliberately not:

- A multi-day trigger audit across many sessions (needs a much larger sample to say
  anything about a skill's real-world hit rate).
- A cost aggregation report across a week or month of sessions and skills.
- A daily batch diff of skill outputs against real-world state (files, tickets, sent
  messages) - that needs access to systems outside the session itself.
- The tool that writes a proposed patch into a skill file and commits it. This skill
  produces the proposal; turning it into a merged change is a separate, human-gated step.

If one of those is what is actually needed, this is the wrong skill for it.

## Cadence: manual only

Run only when the user explicitly asks. Never attach to a per-message hook, never run on
a timer, never volunteer a review in the middle of a task.

The reason is empirical: always-on improvement hooks accumulate candidate findings into
the hundreds while approvals stay near zero. The bottleneck is human review capacity, not
detection. One deliberate pass the user asked for beats a queue nobody reads. If a user
asks for continuous monitoring, explain this tradeoff before agreeing.

## Step 0: Load configuration

Read `config.yaml` from the skill directory. Every threshold, name pattern, currency and
path lives there so the skill can be installed unchanged by anyone. Never hardcode an
organisation name, path, ID or service name into the logic. If `config.yaml` is missing
or unreadable, use the documented defaults and say so once in the output.

Relevant fields: `governance.name_patterns`, `governance.detection_attempts`,
`evidence.repeat_threshold`, `privacy.redaction_style`, `cost.currency`,
`cost.pricing_file`, `cost.jsonl_search_globs`, `output.language`,
`output.render_as_widget`, `output.max_proposal_cards`.

## Step 1: Build the session inventory

Reconstruct from the transcript that is in context:

1. Which skills activated, and at which point.
2. Which tools were called, how often, and which failed or were retried.
3. Where the user corrected, repeated or rephrased an instruction. Corrections are the
   highest-signal evidence in the whole session, because they mark the gap between what
   the tooling did and what the user wanted.
4. Which steps the user performed manually, or asked for step by step, that a skill
   could have carried.

State the inventory as observed facts. If the runtime does not expose skill activation
explicitly, say that it was inferred from the transcript rather than measured.

**Self-assessment caveat.** The agent writing this report is usually the same agent that
ran the session. It is grading its own work with full memory of its own intent, which
biases towards charitable readings. Weight the user's corrections above your own
recollection of what you meant, and say in the output that the assessment is self-reported.

## Step 2: Identify independent findings

Evaluate the three branches below. Unlike a single-verdict review, more than one may fire
in the same session - a session can both misuse an existing skill and also expose a gap
that needs a new one. Each finding that fires produces its own proposal card in Step 8.

**Branch A: a skill was used and had a concrete, nameable defect.**
Qualifying defects are specific and fixable: a trigger that fired on the wrong nuance, an
output format that forced the user to reformat, a missing step the user had to supply, an
instruction that contradicted what the user actually needed. Vague dissatisfaction is not
a defect. If a skill was used and worked, this branch does not fire.
Produces: **Improvement Brief**.

**Branch B: no skill was used, but an installed skill would have fit.**
Only if the user's skill list is actually visible in this runtime. Comparing against a
list you cannot see produces invented findings. Requires repetition evidence, see Step 3.
Produces: **Trigger-Fix Brief**.

**Branch C: neither A nor B, but the session contains a recurring manual workflow.**
A sequence the user walked through by hand that has a stable shape and would plausibly
recur. Requires repetition evidence.
Produces: **New-Skill Brief**, in the interview format used by skill creation tooling:
purpose, three to four phrasings a real user would actually say, an explicit "when not to
use this" boundary, and a step by step procedure.

**Cap and discipline.** Stop at `output.max_proposal_cards` (default 3). If more branches
look live than the cap allows, that is a sign the findings are cut too finely - combine
the ones that share a root cause instead of listing every symptom separately. Never split
one root cause into several cards to look thorough, and never merge two genuinely
independent findings into one card just to stay under the cap; drop the weaker one and
say so in one line instead.

**No branch fires.** Say so plainly in one sentence. Then still deliver Steps 4 and 5. A
run with no proposal card is a successful run.

## Step 3: The repetition gate

Branches B and C require evidence that the pattern occurred in at least
`evidence.repeat_threshold` distinct sessions (default 2). One session is an anecdote.
Building a skill from an anecdote produces skills that never trigger again.

Acceptable evidence, in descending order of strength:

1. Prior sessions actually retrieved through a session search tool, if the runtime has one.
2. Session exports or logs the user supplied in this conversation.
3. The user stating directly that this keeps happening, if
   `evidence.allow_user_attested_repetition` is true. Record it as user-attested.

If none of these is available, do not suppress the observation and do not promote it.
Emit the finding marked exactly:

> Status: unconfirmed. Only one session was available, so the repetition threshold could
> not be checked. Treat this as a hypothesis to watch, not a finding.

Never present a single-session observation as a confirmed pattern, however obvious it
looks. The whole point of the threshold is that obviousness is not evidence.

Templates for all three brief types: `references/brief-templates.md`.

## Step 4: Cost report

Always included, in every run, with exact figures whenever the runtime exposes them.
Never round to "about" when a real number is available - show the figure the source data
actually contains.

If a code execution tool is available, run:

```
python3 scripts/session_metrics.py --session-id <id> --currency <cost.currency>
```

`session_metrics.py` reads the session's own transcript file if the runtime writes one -
Claude Code and Claude Code-based agent runtimes (including Cowork) log a JSONL file per
session with per-turn token usage, at a path the script already knows how to search
(override or extend with `cost.jsonl_search_globs` if the runtime uses a different
location). It reports input, cache-write, cache-read and output tokens, a cost figure
using `cost.pricing_file` if configured, which cost category dominates, and a one-line
optimisation hint when a threshold is crossed (for example, a very large share of cost in
cache-read usually means a large system prompt or instruction file being re-read on every
turn, which shrinking it or splitting unrelated topics into a fresh session would reduce).

**This is a session total, not a per-action breakdown.** Cache-read in particular grows
across the whole session, not per message, so attributing it to one specific action would
be invented precision. Report it as a session sum, and say so.

If the runtime exposes no such file and no other tool can retrieve token counts, write
"not exposed by this runtime" and stop. Do not estimate from message lengths, do not
reason backwards from typical usage, do not produce a plausible-looking number. A
fabricated cost figure is worse than no figure, because the user cannot tell the
difference and may budget against it.

## Step 5: Self-review

A short, direct self-review, always included:

1. What went well - one or two sentences.
2. What went poorly - one or two sentences. If nothing did, say so; do not invent
   criticism to look thorough.
3. **What the user could do differently next time** - one concrete, specific sentence.
   This is the most useful line in the whole report and the one an assessment tends to
   skip, because it requires being direct with the person reading it. Aim it at how the
   session was driven, not at the model: an instruction that could have been given
   up front instead of after two drafts, a file that could have been attached at the
   start, a decision reopened three times that could have been settled once, a task that
   would have been cheaper split into a fresh session. This line becomes the visible tip
   in the widget output (Step 8) - it must stand on its own without the rest of the report.
4. What the agent could do differently next time - one sentence.
5. Whether the session, on balance, was good - a short verdict the user can confirm or
   correct with a single reaction. Do not ask a multi-point survey; one yes/no-shaped
   read is enough, and the user can always add a comment.

Zero criticism is a valid outcome if the session genuinely ran clean. Say that instead of
padding either side.

## Step 6: Privacy gate (blocking, before anything is shown)

Nothing produced by this skill reaches the screen, a file, or another service until it has
passed this gate. Briefs are written to be forwarded, and forwarded text carries whatever
it picked up. Cost figures are exempt - they carry no personal or client information.

Two passes, both required:

**Mechanical pass.** If a code execution tool is available, run
`scripts/leak_scan.py --config config.yaml --input [draft file]`. It flags absolute
filesystem paths, email addresses, long numeric and UUID-shaped identifiers, private or
internal-looking hostnames, and credential-shaped strings. Without code execution, walk
the same categories manually against `references/privacy-checklist.md`.

**Semantic pass.** Regexes do not recognise a customer name. Read the draft and remove or
neutralise: organisation and person names, project and product code names, ticket and
account references, anything that identifies a client, and any detail whose only purpose
is context you already hold. Replace with bracketed placeholders such as `[CLIENT]`,
`[PROJECT]`, `[PATH]`, `[ID]`, per `privacy.redaction_style`.

A brief must stay useful after redaction. If removing identifiers leaves it meaningless,
the brief was describing a client situation rather than a tooling defect. Rewrite it as
the tooling defect, or drop it.

This skill's own text, examples and tests contain no real names, paths or identifiers, and
any contribution to it must keep it that way.

## Step 7: Governance routing

This skill never writes to a repository. It never opens a pull request, never edits a
skill file, never commits. It produces proposals, and a human decides what happens next.

If one or more proposal cards were produced, check whether a compatible skill-governance
service is reachable in this session, following `references/governance-detection.md`. In
short:

- Match available connectors, MCP servers and tools case-insensitively against
  `governance.name_patterns`. Never test for one hardcoded product name.
- A single empty result does not prove absence. Freshly connected services can be missing
  from a tool listing cached from earlier in the session. Retry up to
  `governance.detection_attempts` times (default 2) using a different discovery route the
  second time.
- Detection is runtime-specific. Name the mechanism you used in the output rather than
  implying a universal check.

If detected and callable: offer to submit each card through its tools independently, and
wait for an explicit yes per card. `governance.auto_submit` stays false. Silence,
enthusiasm about one card, or approval of a different card are not consent for this
submission.

If not detected: output each card as Markdown with the note that it can be pasted into a
session where a governance service is reachable. Word it as **"no governance service was
detected in this session"**, never as "no governance service is available" or "you do not
have one". You checked one session through one mechanism; that is all you may claim.

## Step 8: Visualization

Present the summary and any proposal cards as a compact interactive view when the runtime
offers an HTML or widget rendering tool. Otherwise, use the Markdown output template below
for everything - the content is identical either way, only the presentation differs.

`scripts/render_widget.py` is a small, dependency-free module for this. It is
intentionally self-contained rather than importing an organisation's own widget system, so
this skill stays a plain, portable Agent Skill: it exposes `build_summary_card(...)` for
the verdict/cost/tip row and `build_proposal_card(...)` for each finding from Step 2,
joined with `join_cards(...)`.

Design rules the module already follows, and any replacement renderer should keep:

- **Dark-mode safe** with hardcoded light/dark colour pairs rather than relying on host
  CSS variables, which do not reliably inherit into a sandboxed rendering surface.
- **No information behind hover alone.** A `title` attribute tooltip is frequently
  unreachable in a widget iframe (no reliable hover, nothing on touch). The self-review
  tip from Step 5 is always visible as short text; a longer justification, if any, sits
  behind a click-based `<details>` disclosure, never behind hover-only text.
- **One card per independent finding**, never combined - each proposal keeps its own
  accept/decline actions, so approving one is not read as approving all of them.
- **Buttons disable themselves after being pressed**, so a double click cannot send the
  same reaction or submission twice.
- Icons from a neutral outline set, no emoji, so the output does not read as decorated.

If neither an HTML tool nor `render_widget.py` is usable, the Markdown template below is
the complete, sufficient output - it is not a degraded version of the widget, just a
different rendering of the same content.

## Output template

Use this structure, in this order, every run, in Markdown, widget, or both.

```
# Chat Skill Review

## 1. What ran
[skills activated, tools used, corrections observed. Say if inferred rather than measured.]

## 2. Findings
[No finding this session, or one entry per fired branch:]
[Improvement Brief | Trigger-Fix Brief | New-Skill Brief - one sentence on why this branch]

## 3. Proposal cards
[one full brief per finding from references/brief-templates.md, each independently
accept/declineable, or omit this section entirely]
[if applicable: the unconfirmed-status block from Step 3, verbatim, per affected card]

## 4. Session cost
[exact tokens and cost with the source shown, or "not exposed by this runtime"]

## 5. Self-review
[what went well, what went poorly, the one tip for the user, the one tip for the agent,
a short overall verdict the user can confirm or correct]

## 6. Governance routing
[detected and offered for submission, per card | not detected in this session, cards above
are ready to paste]

## 7. Limits of this report
[self-reported assessment, single session or multi-session evidence, what was unavailable]
```

Section 7 is not boilerplate to skip. A user who cannot see how much the report rests on
self-assessment will trust it more than it deserves.

## Hard rules

1. Never write to a repository, never commit, never open a pull request.
2. Never submit anything to an external service without an explicit yes for that specific
   submission.
3. Never output a proposal card or cost report that has not passed the Step 6 privacy gate.
4. Never invent token counts or costs, and never round an exact figure to "about" when the
   source data has more precision.
5. Never claim a pattern that only one session supports.
6. Never say "not available" where the honest statement is "not detected in this session".
7. Never exceed `output.max_proposal_cards`, and never split one root cause into several
   cards, or merge independent findings into one, to manage that count artificially.
8. Never place information behind hover alone; visible text or a click-based disclosure.
9. Never run automatically. Manual invocation only.

## Language

Follow `output.language`. On `auto`, answer in the language the user is writing in,
including every heading, category label and widget caption. For German output use real
umlauts, use "ss" rather than the eszett, and use plain hyphens rather than long dashes.

## Relationship to post-session-advisor

This skill replaces `post-session-advisor` in this repository: the cost report now uses a
working, tested extraction path instead of assuming none exists, the self-review makes the
user-facing tip explicit and visible, findings can span more than one independent proposal
card when the session genuinely contains more than one, and the output can render as a
compact widget. Existing installs of `post-session-advisor` keep working unchanged; new
installs should use this skill instead.
