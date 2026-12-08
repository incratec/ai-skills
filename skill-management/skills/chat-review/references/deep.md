# Deep mode

Adds a root-cause analysis to the review. Starts only with `deep` in the call or after the user accepts the offer. The card follows as usual.

## Output in the reply, before the card

1. Correction table:

   | # | Moment | What was wrong | Root cause | Rule from now on |
   |---|---|---|---|---|

   One row per correction by the user, quoted briefly.
2. Root causes, grouped: missing context, missing rule, rule ignored, wrong tool, wrong assumption, skill gap.
3. Target flow: the steps as they should have run, at most 7 lines.
4. Patch briefs, one per affected skill or instruction file:
   - Target (skill name or file)
   - Change (what to add, change or remove, minimal)
   - Evidence (the row numbers from the table)
   - Test (a prompt that fails today and passes after the change)
5. Open items: what this review cannot decide, with the person who decides.

## Rules

- Each root cause cites a row of the table. No root cause without evidence.
- Prefer removing or shortening a rule over adding one.
- Patch briefs become skill proposals on the card (kind `patch` or `trigger`) and follow Phase 6. Nothing is written in deep mode itself.
