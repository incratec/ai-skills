#!/usr/bin/env python3
"""chat-skill-review - widget renderer (self-contained, no external dependency).

Builds the session review as interactive HTML: a summary card (verdict, cost,
one visible tip) plus, optionally, one independently accept/declineable card
per proposal from Step 2 of SKILL.md.

Deliberately a standalone module rather than importing an organisation's own
widget system - this skill should install unchanged everywhere. If you already
run a central widget renderer, you can swap `build_summary_card`/
`build_proposal_card` for your own, as long as the same design rules hold
(see SKILL.md, Step 8).

Design principles:
- Dark-mode safe via hardcoded light/dark colour pairs (no host CSS variables
  assumed - some widget hosts render in a sandboxed iframe where CSS custom
  properties do not reliably inherit).
- Outline icons only (Tabler's `ti-*` set), no emoji.
- Extra information (for example, the reasoning behind a tip) is click-based
  (<details>/<summary>), never hover-only (a `title` attribute is frequently
  unreachable in a widget iframe, and never reachable on touch).
- Action buttons disable themselves after being clicked (visible feedback, no
  silent double-submit).
"""
import html as _html
import json as _json
import uuid as _uuid

ACCENT = "#3266ad"
ACCENT_BG_DARK = "#0b1626"
ACCENT_TEXT_DARK = "#a3bada"
ACCENT_BG_LIGHT = "#e6edf5"

_ROLES = {
    "success": {"light": ("#e3f3df", "#1f6d2a"), "dark": ("#173a1e", "#7fd99a")},
    "warning": {"light": ("#fdecd2", "#8a5a10"), "dark": ("#3a2a12", "#f5b95c")},
    "danger": {"light": ("#fbe1df", "#a3312d"), "dark": ("#3a1e1c", "#f28b83")},
    "neutral": {"light": ("#eceae3", "#52514e"), "dark": ("#2f2f2d", "#c3c2b7")},
}


def esc(text):
    return _html.escape(str(text)) if text is not None else ""


def _js_string_literal(value):
    """Return a JS string literal for `value`, safe to embed in a double-quoted
    HTML attribute such as onclick="...".

    A browser decodes HTML entities in an attribute value *before* handing the
    result to the JS parser. So replacing a single quote with `&#39;` does not
    protect a single-quoted JS literal: the entity decodes back to `'` first,
    which still closes the string early (or, for a crafted prompt, injects
    arbitrary JS). `json.dumps` produces a correctly escaped, double-quoted JS
    string literal; HTML-escaping *that* protects its embedding in the
    surrounding double-quoted attribute, and the browser's entity-decode step
    yields back exactly the JSON literal intended, not raw user input.
    """
    return esc(_json.dumps(value))


def icon(name, size=16):
    return f'<i class="ti ti-{name}" style="font-size:{size}px;" aria-hidden="true"></i>'


def new_scope():
    return "csr" + _uuid.uuid4().hex[:8]


def _style_block(scope):
    r = _ROLES
    return f"""<style>
.{scope}-surface{{background:#f0efec}}
.{scope}-surface2{{background:#ffffff}}
.{scope}-text{{color:#0b0b0b}}
.{scope}-muted{{color:#6b6a65}}
.{scope}-border{{border-color:#dedcd3}}
.{scope}-icon-box{{background:#eceae3;color:#52514e}}
.{scope}-accent{{background:{ACCENT_BG_LIGHT};color:{ACCENT}}}
.{scope}-role-success{{background:{r['success']['light'][0]};color:{r['success']['light'][1]}}}
.{scope}-role-warning{{background:{r['warning']['light'][0]};color:{r['warning']['light'][1]}}}
.{scope}-role-danger{{background:{r['danger']['light'][0]};color:{r['danger']['light'][1]}}}
.{scope}-role-neutral{{background:{r['neutral']['light'][0]};color:{r['neutral']['light'][1]}}}
.{scope}-btn-primary{{background:{ACCENT};color:#ffffff;border-color:{ACCENT}}}
.{scope}-btn-secondary{{background:#ffffff;color:#0b0b0b;border-color:#dedcd3}}
@media (prefers-color-scheme: dark){{
.{scope}-surface{{background:#232321}}
.{scope}-surface2{{background:#2c2c2a}}
.{scope}-text{{color:#f5f5f4}}
.{scope}-muted{{color:#a8a79f}}
.{scope}-border{{border-color:#3a3936}}
.{scope}-icon-box{{background:#2f2f2d;color:#c3c2b7}}
.{scope}-accent{{background:{ACCENT_BG_DARK};color:{ACCENT_TEXT_DARK}}}
.{scope}-role-success{{background:{r['success']['dark'][0]};color:{r['success']['dark'][1]}}}
.{scope}-role-warning{{background:{r['warning']['dark'][0]};color:{r['warning']['dark'][1]}}}
.{scope}-role-danger{{background:{r['danger']['dark'][0]};color:{r['danger']['dark'][1]}}}
.{scope}-role-neutral{{background:{r['neutral']['dark'][0]};color:{r['neutral']['dark'][1]}}}
.{scope}-btn-secondary{{background:#2c2c2a;color:#f5f5f4;border-color:#3a3936}}
}}
</style>"""


def _sr_only(text):
    return (f'<h2 class="sr-only" style="position:absolute;width:1px;height:1px;'
            f'overflow:hidden;clip:rect(0 0 0 0)">{esc(text)}</h2>')


def _header(scope, title, subtitle=None, title_icon="apps", right_html=""):
    sub = (f'<div class="{scope}-muted" style="font-size:12px;margin-top:2px">'
           f'{esc(subtitle)}</div>') if subtitle else ""
    return f"""<div class="{scope}-surface2 {scope}-border" style="display:flex;align-items:center;
justify-content:space-between;gap:12px;padding:14px 16px;border-bottom:1px solid">
  <div style="display:flex;align-items:center;gap:10px">
    <div class="{scope}-icon-box" style="width:34px;height:34px;border-radius:8px;
display:flex;align-items:center;justify-content:center">{icon(title_icon, 18)}</div>
    <div>
      <div style="font-weight:500;font-size:15px">{esc(title)}</div>
      {sub}
    </div>
  </div>
  {right_html}
</div>"""


def _pill(scope, role, label, icon_name=None):
    ic = icon(icon_name, 13) if icon_name else ""
    return (f'<span class="{scope}-role-{role}" style="display:inline-flex;'
            f'align-items:center;gap:4px;font-size:12px;font-weight:500;'
            f'padding:4px 10px;border-radius:999px;white-space:nowrap">'
            f'{ic}{esc(label)}</span>')


def _action_button(scope, label, prompt, icon_name, primary=True):
    """Sends the prompt via sendPrompt() and then visibly disables itself -
    prevents a silent double-send on a double click."""
    cls = f"{scope}-btn-primary" if primary else f"{scope}-btn-secondary"
    safe_prompt = _js_string_literal(prompt)
    return (f'<button type="button" onclick="this.disabled=true;'
            f"this.style.opacity='0.55';this.style.cursor='default';"
            f'sendPrompt({safe_prompt})" '
            f'class="{cls}" style="flex:1;padding:10px;border:1px solid;'
            f'border-radius:8px;font-size:13px;font-weight:500;cursor:pointer;'
            f'font-family:inherit">{icon(icon_name, 15)} {esc(label)}</button>')


def _tile(scope, icon_name, role, label, value):
    return f"""<div class="{scope}-surface2" style="padding:14px;border-radius:10px;
text-align:center;display:flex;flex-direction:column;align-items:center;gap:8px">
  <div class="{scope}-role-{role}" style="width:34px;height:34px;border-radius:8px;
display:flex;align-items:center;justify-content:center">{icon(icon_name, 17)}</div>
  <div class="{scope}-muted" style="font-size:11px">{esc(label)}</div>
  <div style="font-size:13px;line-height:1.4;font-weight:500">{esc(value)}</div>
</div>"""


def _why_expander(scope, detail_text, label="why?"):
    return f"""<details style="grid-column:3">
  <summary class="{scope}-accent" style="list-style:none;display:inline-flex;
align-items:center;gap:4px;font-size:11px;padding:3px 9px;border-radius:999px;
cursor:pointer;justify-content:center;width:fit-content;margin:0 auto">{icon("info-circle", 12)}{esc(label)}</summary>
  <div class="{scope}-muted" style="font-size:12px;line-height:1.5;margin-top:6px;
padding:0 4px;text-align:left">{esc(detail_text)}</div>
</details>"""


def build_summary_card(period_label, rating_label, cost_label, tip_label, tip_detail,
                        good_prompt="thumbs up, this session was good",
                        bad_prompt="thumbs down, this was not good because:",
                        title="Session summary", title_icon="sparkles"):
    """The primary card: verdict / cost / tip for next time.

    rating_label - short text, e.g. "Good, one correction"
    cost_label - the exact figure as text, e.g. "USD 8.44" (never a rounded
                 "about X" - the number comes straight from session_metrics.py)
    tip_label - the visible short tip (always shown, never hover-only)
    tip_detail - the longer justification, revealed on click
    """
    s = new_scope()
    parts = [
        _sr_only(f"Summary: {rating_label}, cost {cost_label}, tip: {tip_label}."),
        _style_block(s),
        f'<div class="{s}-surface {s}-text" style="width:100%;border:1px solid;'
        f'border-top:3px solid {ACCENT};border-radius:12px;overflow:hidden;'
        f"font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif\">",
        _header(s, title, period_label, title_icon=title_icon),
        '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:16px 16px 6px">',
        _tile(s, "mood-smile", "success", "Verdict", rating_label),
        _tile(s, "coin", "neutral", "Cost", cost_label),
        _tile(s, "bulb", "neutral", "Tip for next time", tip_label),
        '</div>',
        '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:0 16px 8px">',
        '<div></div><div></div>',
        _why_expander(s, tip_detail),
        '</div>',
        f'<div style="padding:6px 16px 16px;display:flex;gap:8px">'
        + _action_button(s, "was good", good_prompt, "thumb-up", primary=False)
        + _action_button(s, "not good - tell me why", bad_prompt, "thumb-down", primary=False)
        + '</div>',
        "</div>",
    ]
    return "".join(parts)


def build_proposal_card(kind_label, target_name, description, accept_prompt,
                         decline_prompt, badge_label="independent decision",
                         icon_name="tool"):
    """One dashed, visually separate card per proposal.

    When more than one proposal fires, call this once per proposal and join
    the results with a spacer - never combine several proposals into one
    card. Each is its own decision with its own actions.
    """
    s = new_scope()
    parts = [
        _sr_only(f"Separate proposal: {kind_label} - {target_name}, independent decision."),
        _style_block(s),
        f'<div class="{s}-surface {s}-text" style="width:100%;border:1px dashed;'
        f'border-radius:12px;overflow:hidden;'
        f"font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif\">",
        _header(s, kind_label, target_name, title_icon=icon_name,
                right_html=_pill(s, "neutral", badge_label, "corner-down-right")),
        f'<div style="padding:4px 16px 14px"><div class="{s}-muted" '
        f'style="font-size:13px;line-height:1.6">{esc(description)}</div></div>',
        f'<div class="{s}-surface2 {s}-border" style="display:flex;gap:10px;padding:14px 16px;border-top:1px solid">'
        + _action_button(s, "accept proposal", accept_prompt, "check", primary=True)
        + _action_button(s, "no thanks", decline_prompt, "x", primary=False)
        + '</div>',
        "</div>",
    ]
    return "".join(parts)


def join_cards(*cards, gap_px=14):
    spacer = f'<div style="height:{gap_px}px"></div>'
    return spacer.join(c for c in cards if c)


if __name__ == "__main__":
    # Self-test: builds an example widget and writes it to ./preview.html so
    # callers can inspect the structure without a real session at hand.
    example = join_cards(
        build_summary_card(
            period_label="Example session",
            rating_label="Good, one correction",
            cost_label="USD 8.44",
            tip_label="State style preferences up front",
            tip_detail="Example text for the click-to-expand justification.",
        ),
        build_proposal_card(
            kind_label="Improvement Brief",
            target_name="chat-skill-review",
            description="Example text for a proposal description.",
            accept_prompt="yes, accept",
            decline_prompt="no thanks",
        ),
    )
    with open("preview.html", "w", encoding="utf-8") as f:
        f.write(example)
    print("wrote preview.html")
