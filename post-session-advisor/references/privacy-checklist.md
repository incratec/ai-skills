# Privacy checklist

Run this before any brief, cost report or suggestion is shown or forwarded. Use it as the
manual equivalent of `scripts/leak_scan.py` when no code execution tool is available, and
as the semantic pass in every case, because the script cannot recognise a name.

## Mechanical categories

The script covers these. Check them by hand if it cannot run.

| Category | Looks like | Replace with |
|---|---|---|
| Absolute paths | a path rooted at a user or drive directory | `[PATH]` |
| Email addresses | any address | `[EMAIL]` |
| Long identifiers | runs of nine or more digits, UUID-shaped strings | `[ID]` |
| Internal hostnames | intranet, corp, local, localhost, private tenant hosts | `[INTERNAL_URL]` |
| Credential shapes | key prefixes, bearer tokens, long opaque secrets | remove entirely, never mask partially |
| Ticket references | project-key plus number patterns | `[TICKET]` |

Credentials are the one category with no placeholder. A partially masked key still tells
an attacker the format, the issuer and often the account. Delete the whole string and tell
the user a credential-shaped string was found and removed, so they can rotate it if it was
real.

## Semantic categories

No regular expression finds these. Read the draft and ask, for each proper noun and each
concrete detail: would a stranger reading only this text learn something about someone who
did not agree to be in it.

- Organisation names, including former employers and third parties mentioned in passing.
- Person names, roles specific enough to identify one person, initials in small teams.
- Project and product code names, internal programme names.
- Contract values, headcounts, deadlines tied to an identifiable party.
- Repository, workspace, board and list names.
- Anything whose only function is context you already have. If a detail is there because
  you remember why it mattered, and it adds nothing for the reader, it is leaking without
  even being useful.

## The redaction test

After redacting, read the brief as if you had never seen the session.

- Still actionable: correct. A tooling defect survives the removal of who it happened to.
- Now meaningless: the brief was about a client situation, not about tooling. Rewrite it
  as the tooling defect or drop it. Do not restore the identifiers to make it readable.

## This skill's own content

The skill body, its references, its configuration and every example in it contain no real
names, paths, identifiers or client references, and no contribution may introduce any.
This is a published skill; its examples travel further than any brief it produces.

When an example needs a concrete-sounding subject, use a bracketed placeholder or an
obviously generic role such as "the reviewer" or "a documentation task". Do not invent a
realistic-looking company name either: readers cannot tell an invented name from a real
one, and a real company may happen to own it.
