# Cost

One total per session, measured. Never estimate, never split per action.

## Sources, in order

1. Session transcript (Claude Code writes one JSONL file per session):

   ```bash
   python3 -I "${CLAUDE_SKILL_DIR}/scripts/session_usage.py" --find "${CLAUDE_SESSION_ID}" --subagents > <work>/usage.json
   ```

   `--find` searches `~/.claude/projects`. A path to the JSONL file works as well. If `${CLAUDE_SESSION_ID}` is not substituted (outside Claude Code), use source 2 or 3.
2. Usage summary of the host (for example the `explain-usage` skill), saved as JSON in the same shape.
3. Neither available: footer "cost not measurable", leave `cost` out of the level criteria.

## Amount

```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/session_cost.py" <work>/usage.json [--pricing <price-file>]
```

- Without `--pricing`: footer with tokens and tool calls only.
- With `--pricing`: models come from the usage file, `--model <id>` overrides them. Amount in the file's currency. Several models in the session: the script uses the highest rate per token type and marks the amount "up to".
- Put `footer` unchanged into the card. Use `driver` and `driver_share` for a finding when one token type dominates.

## Price file

The plugin ships no prices. The user keeps a price file and sets its path in the configuration (`cost.pricing`). Rates in the currency per million tokens:

```json
{
  "currency": "USD",
  "fx": {"currency": "EUR", "rate": 0.92, "date": "YYYY-MM-DD"},
  "models": {
    "<model-id or prefix>": {"input": 0, "cache_write": 0, "cache_read": 0, "output": 0}
  }
}
```

`fx` is optional and converts the amount. Model IDs match exactly, else by the longest prefix.
