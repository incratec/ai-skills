# Brief templates

Three templates, one per branch. Fill every field or delete it; a field left as a
placeholder tells the reviewer nothing and costs them time to discover that.

All examples below are synthetic. Keep it that way.

---

## Improvement Brief (Branch A)

For a skill that ran and had a specific, fixable defect.

```markdown
# Improvement Brief: [skill name]

**Branch:** A (skill used, defect observed)
**Evidence:** this session
**Proposed by:** post-session-advisor
**Status:** proposal only, no changes made

## What happened
[Two to four sentences. What the skill did, what the user needed instead.
Quote the correction if the user made one; it is the strongest evidence available.]

## Defect
[One sentence naming exactly one thing. If you need "and", you have two defects:
pick the one the user actually hit.]

## Proposed change
[The concrete edit. Quote the current wording and the proposed wording so a
reviewer can diff them without opening the file.]

Current:
> [existing line or section]

Proposed:
> [replacement]

## Why this and not something broader
[Guard against scope creep. State what you deliberately did not change.]

## Risk
[What this edit could break. Which currently-working case might regress.
"None identified" is acceptable if you actually looked.]

## Verification
[How the reviewer can tell the edit worked. Ideally a phrasing to try and the
behaviour to expect.]
```

---

## Trigger-Fix Brief (Branch B)

For an installed skill that would have fitted but did not activate. Only when the
skill list is genuinely visible in this runtime.

```markdown
# Trigger-Fix Brief: [skill name]

**Branch:** B (skill existed, did not trigger)
**Evidence:** [retrieved from N prior sessions | user-attested | single session]
**Status:** proposal only, no changes made

## The request that did not trigger it
> [what the user actually typed, redacted]

## Why it should have triggered
[Map the request to the skill's stated purpose. If the mapping needs three steps
of reasoning, the skill probably should not have triggered and this brief is wrong.]

## Why it probably did not
[One of: description lacks the phrasing family the user used; description is
abstract where the user is concrete; a neighbouring skill matched more strongly;
the request was too simple to warrant loading a skill. Name which.]

## Proposed description change
Current:
> [current description]

Proposed:
> [proposed description]

## Overtrigger check
[Two or three nearby requests that must still NOT trigger this skill after the
change. A trigger fix that catches everything is a regression, not a fix.]

## Evidence detail
[Which sessions, how they were retrieved. If the threshold was not met, carry the
unconfirmed-status block through into the report verbatim.]
```

---

## New-Skill Brief (Branch C)

For a recurring manual workflow with no skill behind it. Interview format, so it can
be handed to skill creation tooling without a second round of questions.

```markdown
# New-Skill Brief: [proposed name, lowercase-with-hyphens]

**Branch:** C (recurring manual workflow)
**Evidence:** [retrieved from N prior sessions | user-attested | single session]
**Status:** proposal only, no skill created

## Purpose
[What this would let the agent do, in two sentences. Written so someone who was not
in the session understands the job.]

## Trigger phrasings
[Three to four things a real user would actually say. Real phrasings, with the
hesitation and shorthand people use. Not polished feature descriptions.]
1. "[phrasing]"
2. "[phrasing]"
3. "[phrasing]"

## When not to use this
[The boundary. Name the neighbouring skills or tasks that look similar and belong
elsewhere. A skill without a stated boundary will steal requests from its neighbours.]

## Procedure
[Numbered steps, imperative, in the order they happened in the session. Include the
decision points where the user had to choose, and what governed the choice.]
1. [step]
2. [step]
3. [step]

## Inputs and outputs
Inputs: [what it needs to start, and where that comes from]
Outputs: [what it produces, in what shape, where it goes]

## Configuration this would need
[Anything organisation-specific, so it stays in a config file instead of the body.]

## Why a skill rather than a prompt
[If the answer is "the user typed it once and it was long", that is not a skill.
State the repetition that justifies it.]
```
