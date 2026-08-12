---
name: post-session-advisor
description: Audits a finished chat session and turns what actually happened into concrete, reviewable skill improvement proposals. Use it when the user says "audit this session", "review this chat", "post-session review", "what could I improve about my skills", "Session auswerten", "Skill-Audit für diesen Chat", "Chat-Retro", or asks why a skill did not trigger when it should have. Produces at most one proposal brief per run (improve an existing skill, fix a skill trigger, or draft a new skill) plus a session cost report and one to three improvement suggestions. Always offer it when a user wants to learn from a session that just ended. Do not use it mid-task to plan work, to write or commit skill files, or to validate a skill repository, because it only produces proposals and never writes anywhere.
compatibility: Runs on any agent runtime that can read its own session transcript. Optional extras: a code execution tool for scripts/leak_scan.py, a connector or MCP registry for governance-service detection, and a prior-session search tool for repetition evidence. Degrades gracefully and states which parts were unavailable.
metadata:
  version: 0.1.0
  status: draft
---

# Post-Session Advisor

> **Deprecated.** Superseded by
> [`chat-skill-review`](../chat-skill-review), which fixes the cost report
> below (it no longer assumes token counts are unavailable), adds an explicit
> self-review tip, and can report more than one independent finding per run.
> This skill keeps working for existing installs and receives no further
> features.

Turn one finished session into one reviewable proposal. Not a monitor, not a linter,
not a committer. A single manual pass at the end of a session that answers: did the
tooling serve this work, and if not, what precisely should change.

The value is in restraint. An advisor that reports something every time trains the
user to ignore it. Most sessions produce no brief, and that is the correct outcome.

## Cadence: manual only

Run only when the user explicitly asks. Never attach to a per-message hook, never
run on a timer, never volunteer a brief in the middle of a task.

The reason is empirical: always-on improvement hooks accumulate candidate findings
into the hundreds while approvals stay near zero. The bottleneck is human review
capacity, not detection. One deliberate pass the user asked for beats a queue nobody
reads. If a user asks for continuous monitoring, explain this tradeoff before agreeing.

## Step 0: Load configuration

Read `config.yaml` from the skill directory. Every threshold, name pattern and
currency lives there so the skill can be installed unchanged by anyone. Never hardcode
an organisation name, path, ID or service name into the logic. If `config.yaml` is
missing or unreadable, use the documented defaults and say so once in the output.

Relevant fields: `governance.name_patterns`, `governance.detection_attempts`,
`evidence.repeat_threshold`, `privacy.redaction_style`, `cost.currency`,
`output.language`, `output.max_suggestions`.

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

## Step 2: Decide which single branch applies

Evaluate in order and stop at the first branch that fires. At most one brief per run.

**Branch A: a skill was used and had a concrete, nameable defect.**
Qualifying defects are specific and fixable: a trigger that fired on the wrong nuance,
an output format that forced the user to reformat, a missing step that the user had to
supply, an instruction that contradicted what the user actually needed. Vague
dissatisfaction is not a defect. If a skill was used and worked, this branch does not
fire, and that is a normal result.
Produces: **Improvement Brief**.

**Branch B: no skill was used, but an installed skill would have fit.**
Only if the user's skill list is actually visible in this runtime. Comparing against a
list you cannot see produces invented findings. This branch additionally requires
repetition evidence, see Step 3.
Produces: **Trigger-Fix Brief**.

**Branch C: neither A nor B, but the session contains a recurring manual workflow.**
A sequence the user walked through by hand that has a stable shape and would plausibly
recur. Also requires repetition evidence.
Produces: **New-Skill Brief**, in the interview format used by skill creation tooling:
purpose, three to four phrasings a real user would actually say, an explicit "when not
to use this" boundary, and a step by step procedure.

**No branch fires.** Say so plainly in one sentence. Then still deliver Step 4 and
Step 5. A run with no brief is a successful run.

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
Emit the brief marked exactly:

> Status: unconfirmed. Only one session was available, so the repetition threshold
> could not be checked. Treat this as a hypothesis to watch, not a finding.

Never present a single-session observation as a confirmed pattern, however obvious it
looks. The whole point of the threshold is that obviousness is not evidence.

Templates for all three brief types: `references/brief-templates.md`.

## Step 4: Cost report

Always included, in every run, regardless of whether a brief was produced.

Report token usage for the session if the runtime exposes it, and monetary cost in
`cost.currency` if `cost.model_prices` is configured for the model in use. Show the
arithmetic so the user can check it.

If the runtime does not expose token counts, write "not exposed by this runtime" and
stop. Do not estimate from message lengths, do not reason backwards from typical usage,
do not produce a plausible-looking number. A fabricated cost figure is worse than no
figure, because the user cannot tell the difference and may budget against it.

## Step 5: Suggestions

One to three concrete suggestions for the user, capped by `output.max_suggestions`,
independent of whether any branch fired. Aim these at how the user drove the session,
not at the model: an instruction that could have been front-loaded, a file that could
have been attached at the start, a decision that was reopened three times and could have
been settled once, a task better split into a fresh session.

Zero suggestions is allowed if the session genuinely ran clean. Say that instead of
padding.

## Step 6: Privacy gate (blocking, before anything is shown)

Nothing produced by this skill reaches the screen, a file, or another service until it
has passed this gate. Briefs are written to be forwarded, and forwarded text carries
whatever it picked up.

Two passes, both required:

**Mechanical pass.** If a code execution tool is available, run
`scripts/leak_scan.py --config config.yaml --input [draft file]`. It flags absolute
filesystem paths, email addresses, long numeric and UUID-shaped identifiers, private or
internal-looking hostnames, and credential-shaped strings. Without code execution, walk
the same categories manually against `references/privacy-checklist.md`.

**Semantic pass.** Regexes do not recognise a customer name. Read the draft and remove
or neutralise: organisation and person names, project and product code names, ticket and
account references, anything that identifies a client, and any detail whose only purpose
is context you already hold. Replace with bracketed placeholders such as
`[CLIENT]`, `[PROJECT]`, `[PATH]`, `[ID]`, per `privacy.redaction_style`.

A brief must stay useful after redaction. If removing identifiers leaves it meaningless,
the brief was describing a client situation rather than a tooling defect. Rewrite it as
the tooling defect, or drop it.

This skill's own text, examples and tests contain no real names, paths or identifiers,
and any contribution to it must keep it that way.

## Step 7: Governance routing

This skill never writes to a repository. It never opens a pull request, never edits a
skill file, never commits. It produces a proposal, and a human decides what happens next.

If a brief was produced, check whether a compatible skill-governance service is reachable
in this session, following `references/governance-detection.md`. In short:

- Match available connectors, MCP servers and tools case-insensitively against
  `governance.name_patterns`. Never test for one hardcoded product name.
- A single empty result does not prove absence. Freshly connected services can be missing
  from a tool listing that is cached from earlier in the session. Retry up to
  `governance.detection_attempts` times (default 2) using a different discovery route the
  second time.
- Detection is runtime-specific. Name the mechanism you used in the output rather than
  implying a universal check.

If detected and callable: offer to submit the brief through its tools, and wait for an
explicit yes. `governance.auto_submit` stays false. Silence, enthusiasm about the brief,
or a previous approval in this session are not consent for this submission.

If not detected: output the brief as Markdown with the note that it can be pasted into a
session where a governance service is reachable. Word it as **"no governance service was
detected in this session"**, never as "no governance service is available" or "you do not
have one". You checked one session through one mechanism; that is all you may claim.

## Output template

Use this structure, in this order, every run.

```
# Session Advisor Report

## 1. What ran
[skills activated, tools used, corrections observed. Say if inferred rather than measured.]

## 2. Finding
[Improvement Brief | Trigger-Fix Brief | New-Skill Brief | No finding this session]
[one sentence on why this branch and not the others]

## 3. Brief
[full brief from references/brief-templates.md, or omit this section entirely]
[if applicable: the unconfirmed-status block from Step 3, verbatim]

## 4. Session cost
[tokens, cost with arithmetic, or "not exposed by this runtime"]

## 5. Suggestions
[1 to 3 items, or an explicit "nothing to suggest, this session ran clean"]

## 6. Governance routing
[detected and offered for submission | not detected in this session, brief above is ready to paste]

## 7. Limits of this report
[self-reported assessment, single session or multi session, what was unavailable]
```

Section 7 is not boilerplate to skip. A user who cannot see how much the report rests on
self-assessment will trust it more than it deserves.

## Hard rules

1. Never write to a repository, never commit, never open a pull request.
2. Never submit anything to an external service without an explicit yes for that submission.
3. Never output a brief or cost report that has not passed the Step 6 privacy gate.
4. Never invent token counts or costs.
5. Never claim a pattern that only one session supports.
6. Never say "not available" where the honest statement is "not detected in this session".
7. Never produce more than one brief per run. If two branches look live, take the earlier
   one and mention the other in one line under Suggestions.
8. Never run automatically. Manual invocation only.

## Language

Follow `output.language`. On `auto`, answer in the language the user is writing in. For
German output use real umlauts, use "ss" rather than the eszett, and use plain hyphens
rather than long dashes.
