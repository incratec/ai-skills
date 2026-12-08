# Findings

## Tiles

| Tile | Content |
|---|---|
| Went well | Results delivered, good decisions, smooth steps |
| Went wrong | Corrections, broken rules, rework, wrong assumptions |
| Better - you | Coaching for the user, with a suggested wording |
| Better - AI | What the AI should do differently, as a rule |

At most 3 entries per tile, at most 160 characters each. Each entry names a concrete moment of this session. No generic advice.

## Coaching rubric (Better - you)

Check the user's requests against six points and name only the one with the biggest effect:

- Purpose: was the goal stated?
- Format: was the expected output named (file type, length, language)?
- Context: were sources, examples or constraints given?
- Order: were the steps in a workable order?
- Split: should a large request have been split?
- Approval: were approval points set before writes?

Give a short suggested wording, for example: `Next time: "Draft only, I approve before anything is sent."`

## Skill proposals

| Kind | When |
|---|---|
| patch | An existing skill caused a correction or missed a rule |
| new | A repeated workflow has no skill |
| trigger | A skill should have started and did not, or started and should not have |

Maturity:
- observe: seen once, no clear rule yet. Keep in the record only, not on the card.
- propose: seen at least twice, or one clear correction with a rule. Show on the card.

Each proposal: `id` (S1 to S4), `kind`, `title` (at most 60 characters), `evidence` (one quote or moment, at most 120 characters).

## Level criteria

Collect for `level_score.py`:

| Key | Content |
|---|---|
| cost | `{"amount": <session cost>, "median": <median of cost.amount over stored records, or null>}` |
| errors | Corrections caused by missing input from the user |
| potential | Coaching rubric points missed (0 to 6) |
| actions | `{"results": <delivered results>, "messages": <user messages>}` |
| skills | `{"used": <skills used>, "own_proposal": <true if the user proposed one>}` |

Leave out a criterion that was not measured (for example `cost` without a measurement). The script scales the points over the criteria given.
