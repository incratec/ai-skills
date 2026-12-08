# Configuration

Optional JSON file. The first one found wins:

1. `.claude/chat-review.json` in the project
2. `~/.claude/chat-review.json`

Without a file the defaults apply: no price file, nothing stored, route `propose_skills`.

```json
{
  "lang": "en",
  "accent": "#2563eb",
  "cost": {"pricing": "~/.claude/prices.json"},
  "storage": {
    "records": "~/chat-reviews",
    "save_coaching": false,
    "save_level": false,
    "lessons": null
  },
  "apply": "propose_skills"
}
```

| Key | Default | Meaning |
|---|---|---|
| `lang` | language of the user | Card labels, `en` or `de` |
| `accent` | `#2563eb` | Card accent color, hex |
| `cost.pricing` | none | Path to the price file ([cost.md](cost.md)) |
| `storage.records` | none | Folder for one JSON record per session; none = store nothing |
| `storage.save_coaching` | `false` | Store the "Better - you" tile and the free text |
| `storage.save_level` | `false` | Store the level |
| `storage.lessons` | none | Markdown file for one line per broken rule |
| `apply` | `propose_skills` | `propose_skills`, `skill-creator`, `brief` or `none` |

## Record

File name `<YYYY-MM-DD>-<card_id>.json` in `storage.records`:

```json
{
  "card_id": "a1b2c3",
  "date": "YYYY-MM-DD",
  "request": "<one line>",
  "score": 4,
  "skills_selected": ["S1"],
  "proposals": [{"id": "S1", "kind": "patch", "title": "...", "evidence": "...", "maturity": "propose"}],
  "observations": [{"kind": "new", "title": "...", "evidence": "..."}],
  "cost": {"footer": "..."},
  "findings": {"went_well": [], "went_wrong": [], "better_ai": []}
}
```

Add `better_you`, `friction` and `level` only when the matching `save_` key is `true`.
