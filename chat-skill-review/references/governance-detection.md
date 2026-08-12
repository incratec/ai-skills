# Detecting a skill-governance service

A skill-governance service is any external service that accepts a proposed skill change,
validates it against a repository's rules, and turns it into a reviewable submission.
This skill produces the proposal; a governance service is one possible destination for it.

Nothing here is required. Without a governance service the skill is fully functional: the
brief is printed as Markdown and the user routes it themselves.

## Match generically, never on one product name

Take `governance.name_patterns` from `config.yaml` and match each pattern
case-insensitively against the names and descriptions of connectors, MCP servers and
tools that are available in this session. Any hit is a candidate.

Testing for a single hardcoded product name would make every compatible service invisible
and would quietly couple this skill to one vendor. The pattern list is configuration for
exactly that reason. A user who runs a different governance service adds one line.

## Detection is runtime-specific, and say which one you used

There is no portable API for "what is connected right now". Each runtime exposes it
differently:

- Agent desktop and chat clients with a connector registry: query the connector or
  registry listing tool the client provides.
- Runtimes with a searchable or deferred tool list: search the tool catalogue for the
  configured patterns.
- CLI-style agents with MCP server configuration: read the configured server list.
- Runtimes with none of the above: no detection is possible. Say that.

Name the mechanism you used in the output, for example "searched the session tool
catalogue" or "read the connector list". A bare "checked" invites the user to assume a
completeness the check does not have.

## Absence of a hit is not evidence of absence

A single empty result does not establish that no service exists. The common failure is a
race: a service connected shortly before or during the session is not yet present in a
listing that was assembled earlier, so it reads as missing while being perfectly callable.

Therefore:

1. Attempt detection.
2. If nothing matches, attempt again up to `governance.detection_attempts` (default 2),
   using a different route where the runtime offers one. Repeating the identical query
   against the same cached listing does not add information.
3. Still nothing: choose the fallback, and word it as not detected.

## Wording rules

| Situation | Say | Never say |
|---|---|---|
| Patterns matched, tools callable | detected, and callable in this session | |
| Patterns matched, calls fail | detected but not callable in this session, [error] | is broken |
| No match after all attempts | no governance service was detected in this session | none is available, you do not have one, none is installed |
| Runtime exposes no discovery | this runtime does not expose a way to check | none is available |

The distinction is not pedantry. "You do not have one" is a claim about the user's setup
that this skill has no standing to make, and a user who believes it may go and buy or
build something they already have.

## Submission requires an explicit yes

If a service is detected and callable, offer submission and stop. Wait.

Consent is per submission. It does not carry over from an earlier submission in the same
session, from the user liking the brief, from the user saying the brief is accurate, or
from `governance.auto_submit` being set. That setting is false and unsupported when true.

Before submitting, show exactly what will be sent, post-redaction. The user is consenting
to specific text leaving the session, and they can only consent to text they have seen.

## Fallback output

No service detected, or detected but not callable:

> No governance service was detected in this session. The brief above is complete and
> self-contained. Paste it into a session where a governance service is reachable, or
> hand it to whoever maintains the skill.

The brief must be self-contained for this to be true. Check that it carries its own
context and does not refer to "the session above".
