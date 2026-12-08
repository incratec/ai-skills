#!/usr/bin/env python3
"""Render the chat-review card as a self-contained HTML fragment.

Usage:
  python3 render_card.py <card.json|->   prints the HTML fragment to stdout
  python3 render_card.py --check <card.json|->   validates only, prints findings

Input (JSON object):
{
  "card_id": "k3m9qa",                      # required, 4 to 12 chars a-z 0-9
  "lang": "en",                             # optional, "en" (default) or "de"
  "accent": "#3266ad",                      # optional, one hex colour
  "findings": {"went_well": [], "went_wrong": [], "better_you": [], "better_ai": []},
  "skills": [{"id": "S1", "kind": "patch|new|trigger", "title": "...", "evidence": "..."}],
  "footer": "Cost USD 3.10 · 24 tool calls · 0 corrections",   # optional
  "level": {...}                            # optional, output of level_score.py
}

The fragment carries its own light and dark colours (no host CSS variables), so it stays
readable inside a sandboxed iframe in either mode. Rating, free text and selection only
change the display. "Send" requires a rating, then locks the card and sends exactly one
message through the host's sendPrompt function:

  [chat-review v1 | card=<card_id>]
  score: <1-5>
  skills: <S1,S3 or none>
  friction: "<free text, no line breaks or double quotes, max 500 chars>"

Exit codes: 0 ok, 1 invalid input.
"""
import html
import json
import re
import sys
import uuid

PREFIX = "[chat-review v1 | card="
TILES = (("went_well", "success", "thumb-up"), ("went_wrong", "danger", "alert-triangle"),
         ("better_you", "info", "user"), ("better_ai", "neutral", "robot"))
KINDS = ("patch", "new", "trigger")
LABELS = {
    "en": {
        "went_well": "Went well", "went_wrong": "Went wrong",
        "better_you": "Better next time - you", "better_ai": "Better next time - AI",
        "patch": "Patch", "new": "New", "trigger": "Trigger",
        "value": "Value", "value_n": "Value {v}", "friction": "What got in the way? (optional)",
        "proposals": "Skill proposals", "evidence": "Evidence", "implement": "Implement",
        "selected": "Selected", "select_all": "Select all", "deselect_all": "Deselect all",
        "send": "Send", "sent": "Sent", "need_score": "Please choose a value first",
        "no_send": "Sending is not available here", "send_failed": "Sending failed, please try again",
        "strong": "Strong", "tip": "Tip",
        "level_aria": "Level {s} of 5: {name}, {p} of {m} points",
        "heading": "Session review with rating, findings and skill proposals.",
    },
    "de": {
        "went_well": "Gut", "went_wrong": "Schlecht",
        "better_you": "Besser - du", "better_ai": "Besser - KI",
        "patch": "Patch", "new": "Neu", "trigger": "Trigger",
        "value": "Mehrwert", "value_n": "Mehrwert {v}", "friction": "Was hat dich gestört? (optional)",
        "proposals": "Skill-Vorschläge", "evidence": "Beleg", "implement": "Umsetzen",
        "selected": "Ausgewählt", "select_all": "Alle auswählen", "deselect_all": "Alle abwählen",
        "send": "Senden", "sent": "Gesendet", "need_score": "Bitte zuerst den Mehrwert wählen",
        "no_send": "Senden ist hier nicht verfügbar", "send_failed": "Senden fehlgeschlagen, bitte erneut versuchen",
        "strong": "Stark", "tip": "Tipp",
        "level_aria": "Level {s} von 5: {name}, {p} von {m} Punkten",
        "heading": "Fazit der Session mit Bewertung, Befunden und Skill-Vorschlägen.",
    },
}
ROLES = {  # fixed light/dark pairs (background, text)
    "success": (("#e3f3df", "#1f6d2a"), ("#173a1e", "#7fd99a")),
    "danger": (("#fbe1df", "#a3312d"), ("#3a1e1c", "#f28b83")),
    "info": (("#e6f1fb", "#0c447c"), ("#0c2d4f", "#b5d4f4")),
    "neutral": (("#eceae3", "#52514e"), ("#2f2f2d", "#c3c2b7")),
}
DEFAULT_ACCENT = "#3266ad"
_ID = re.compile(r"S[1-4]")
_CARD_ID = re.compile(r"[a-z0-9]{4,12}")
_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}")


def esc(x):
    return html.escape("" if x is None else str(x), quote=True)


def _text(x, limit):
    return isinstance(x, str) and x.strip() != "" and len(x) <= limit


def _int(x, lo, hi):
    return isinstance(x, int) and not isinstance(x, bool) and lo <= x <= hi


def check(card):
    """Return a list of findings; empty means valid. Never raises."""
    if not isinstance(card, dict):
        return ["card is not a JSON object"]
    out = []
    if not (isinstance(card.get("card_id"), str) and _CARD_ID.fullmatch(card["card_id"])):
        out.append("card_id: 4 to 12 characters a-z and 0-9")
    if card.get("lang", "en") not in LABELS:
        out.append("lang: 'en' or 'de'")
    if card.get("accent") is not None and not (isinstance(card["accent"], str) and _HEX.fullmatch(card["accent"])):
        out.append("accent: hex colour such as #3266ad")
    findings = card.get("findings")
    if not isinstance(findings, dict):
        out.append("findings: object expected")
        findings = {}
    for key, *_ in TILES:
        items = findings.get(key, [])
        if not isinstance(items, list) or len(items) > 3:
            out.append(f"findings.{key}: list with at most 3 entries")
            continue
        for t in items:
            if not _text(t, 160):
                out.append(f"findings.{key}: entry empty or longer than 160 characters")
    skills = card.get("skills", [])
    if not isinstance(skills, list) or len(skills) > 4:
        out.append("skills: list with at most 4 entries")
        skills = []
    seen = set()
    for s in skills:
        if not isinstance(s, dict):
            out.append("skills: entry is not an object")
            continue
        sid = s.get("id")
        if not (isinstance(sid, str) and _ID.fullmatch(sid)):
            out.append(f"skills: invalid id {sid!r} (S1 to S4)")
        elif sid in seen:
            out.append(f"skills: duplicate id {sid!r}")
        else:
            seen.add(sid)
        if s.get("kind") not in KINDS:
            out.append(f"skills.{sid}.kind: patch, new or trigger")
        for f, n in (("title", 60), ("evidence", 120)):
            if not _text(s.get(f), n):
                out.append(f"skills.{sid}.{f}: empty or longer than {n} characters")
    footer = card.get("footer")
    if footer is not None and not (isinstance(footer, str) and len(footer) <= 120):
        out.append("footer: text with at most 120 characters")
    if card.get("level") is not None:
        out.extend(_check_level(card["level"]))
    return out


def _check_level(lv):
    if not isinstance(lv, dict):
        return ["level: object expected"]
    out = []
    if not (isinstance(lv.get("emoji"), str) and 1 <= len(lv["emoji"]) <= 8):
        out.append("level.emoji: 1 to 8 characters")
    if not _text(lv.get("name"), 30):
        out.append("level.name: text with at most 30 characters")
    if not _int(lv.get("level"), 1, 5):
        out.append("level.level: integer 1 to 5")
    if not _int(lv.get("max"), 1, 20):
        out.append("level.max: integer 1 to 20")
    elif not _int(lv.get("points"), 0, lv["max"]):
        out.append("level.points: integer 0 to max")
    if lv.get("strength") is not None and not _text(lv["strength"], 40):
        out.append("level.strength: text with at most 40 characters")
    if lv.get("tip") is not None and not _text(lv["tip"], 70):
        out.append("level.tip: text with at most 70 characters")
    return out


def _rgb(hex_color):
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, ratio):
    x, y = _rgb(a), _rgb(b)
    return "#" + "".join(f"{max(0, min(255, round(x[i] + (y[i] - x[i]) * ratio))):02x}" for i in range(3))


def _lum(hex_color):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(hex_color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _on(bg):
    """White or near-black text, whichever contrasts more with bg."""
    lum = _lum(bg)
    return "#ffffff" if 1.05 / (lum + 0.05) >= (lum + 0.05) / (_lum("#0b0b0b") + 0.05) else "#0b0b0b"


def _style(s, accent):
    btn_dark = accent if _lum(accent) > 0.55 else _mix(accent, "#ffffff", 0.55)
    light = [f".{s}-surface{{background:#f0efec}}", f".{s}-surface2{{background:#ffffff}}",
             f".{s}-text{{color:#0b0b0b}}", f".{s}-muted{{color:#6b6a65}}", f".{s}-border{{border-color:#dedcd3}}",
             f".{s}-btn-primary{{background:{accent};color:{_on(accent)};border-color:{accent}}}",
             f".{s}-btn-secondary{{background:#ffffff;color:#0b0b0b;border-color:#8e8c84}}",
             f".{s}-btn:focus-visible{{outline:2px solid #1d4f91;outline-offset:2px}}",
             f".{s}-btn:disabled{{opacity:.55;cursor:default}}"]
    dark = [f".{s}-surface{{background:#232321}}", f".{s}-surface2{{background:#2c2c2a}}",
            f".{s}-text{{color:#f5f5f4}}", f".{s}-muted{{color:#a8a79f}}", f".{s}-border{{border-color:#3a3936}}",
            f".{s}-btn-primary{{background:{btn_dark};color:{_on(btn_dark)};border-color:{btn_dark}}}",
            f".{s}-btn-secondary{{background:#2c2c2a;color:#f5f5f4;border-color:#8a8983}}",
            f".{s}-btn:focus-visible{{outline-color:#9cc2f0}}"]
    for role, (lt, dk) in ROLES.items():
        light.append(f".{s}-role-{role}{{background:{lt[0]};color:{lt[1]}}}")
        dark.append(f".{s}-role-{role}{{background:{dk[0]};color:{dk[1]}}}")
    return ("<style>" + "".join(light) + "@media (prefers-color-scheme: dark){" + "".join(dark) + "}</style>")


def _icon(name, size=14):
    return f'<i class="ti ti-{name}" style="font-size:{size}px" aria-hidden="true"></i>'


def _js_str(value):
    """JSON literal that is safe inside a <script> element."""
    return (json.dumps(value, ensure_ascii=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def _level_line(s, lv, t):
    strength = (f'<span class="{s}-role-success" style="flex:none;font-size:12px;padding:2px 8px;'
                f'border-radius:999px">{esc(t["strong"])}: {esc(lv["strength"])}</span>' if lv.get("strength") else "")
    tip = (f'<span class="{s}-muted" title="{esc(lv["tip"])}" style="font-size:13px;flex:1 1 auto;min-width:0;'
           f'overflow:hidden;text-overflow:ellipsis">{esc(t["tip"])}: {esc(lv["tip"])}</span>' if lv.get("tip") else "")
    aria = t["level_aria"].format(s=lv["level"], name=lv["name"], p=lv["points"], m=lv["max"])
    return (f'<div class="{s}-surface" role="group" aria-label="{esc(aria)}" style="display:flex;align-items:center;'
            f'gap:10px;white-space:nowrap;overflow:hidden;border-radius:8px;padding:8px 10px;margin-bottom:12px">'
            f'<span aria-hidden="true" style="flex:none;font-size:20px;line-height:1">{esc(lv["emoji"])}</span>'
            f'<span style="flex:none;font-size:14px;font-weight:500">{esc(lv["name"])} '
            f'<span class="{s}-muted" style="font-weight:400">{lv["points"]}/{lv["max"]}</span></span>'
            f'{strength}{tip}</div>')


def _tile(s, role, title, ic, items):
    lis = "".join(f"<li>{esc(x)}</li>" for x in items) or "<li>-</li>"
    return (f'<div class="{s}-role-{role}" style="border-radius:8px;padding:10px 12px;font-size:13px;line-height:1.5">'
            f'<div style="font-size:12px;font-weight:500;margin-bottom:2px">{_icon(ic)} {esc(title)}</div>'
            f'<ul style="margin:0;padding-left:16px">{lis}</ul></div>')


def render(card):
    """HTML fragment for a valid card. Raises ValueError with the findings otherwise."""
    findings = check(card)
    if findings:
        raise ValueError("invalid card: " + "; ".join(findings))
    t = LABELS[card.get("lang", "en")]
    s = "cr" + uuid.uuid4().hex[:8]
    sec = f"{s}-btn {s}-btn-secondary"
    bst = ("min-height:36px;padding:6px 12px;border-width:1px;border-style:solid;border-radius:8px;"
           "font-size:13px;font-weight:500;cursor:pointer;font-family:inherit")
    score = "".join(f'<button type="button" data-v="{v}" class="{sec} {s}-sc" style="{bst};min-width:40px" '
                    f'aria-pressed="false" aria-label="{esc(t["value_n"].format(v=v))}">{v}</button>'
                    for v in range(1, 6))
    head = (f'<div role="group" aria-label="{esc(t["value"])}" style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">'
            f'<span class="{s}-muted" style="font-size:13px;margin-right:6px">{esc(t["value"])}</span>{score}</div>'
            f'<textarea id="{s}-tx" maxlength="500" rows="2" aria-label="{esc(t["friction"])}" '
            f'placeholder="{esc(t["friction"])}" class="{s}-surface2 {s}-text {s}-border" style="width:100%;'
            f'box-sizing:border-box;margin-top:8px;border-width:1px;border-style:solid;border-radius:8px;padding:8px;'
            f'font-size:13px;font-family:inherit"></textarea>')
    f = card.get("findings") or {}
    tiles = "".join(_tile(s, role, t[key], ic, f.get(key, [])) for key, role, ic in TILES)
    grid = f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-top:12px">{tiles}</div>'
    skills = card.get("skills") or []
    rows = "".join(
        f'<div class="{s}-border" style="display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;'
        f'border-top-width:1px;border-top-style:solid;padding:8px 0;font-size:13px">'
        f'<div><span class="{s}-role-neutral" style="font-size:11px;font-weight:500;padding:1px 8px;border-radius:999px;'
        f'margin-right:6px">{esc(t[x["kind"]])}</span>{esc(x["title"])}'
        f'<div class="{s}-muted" style="font-size:12px;margin-top:2px">{esc(t["evidence"])}: {esc(x["evidence"])}</div></div>'
        f'<button type="button" data-id="{esc(x["id"])}" class="{sec} {s}-tg" style="{bst}" aria-pressed="false">'
        f'{esc(t["implement"])}</button></div>' for x in skills)
    block = ""
    if skills:
        all_btn = (f'<button type="button" class="{sec} {s}-all" style="{bst}">{esc(t["select_all"])}</button>'
                   if len(skills) > 1 else "")
        block = (f'<div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px">'
                 f'<span class="{s}-muted" style="font-size:13px">{esc(t["proposals"])}</span>{all_btn}</div>{rows}')
    send = (f'<div class="{s}-border" style="display:flex;justify-content:space-between;align-items:center;gap:10px;'
            f'flex-wrap:wrap;border-top-width:1px;border-top-style:solid;padding-top:10px;margin-top:4px">'
            f'<span class="{s}-muted" style="font-size:12px">{esc(card.get("footer") or "")}</span>'
            f'<span style="display:flex;align-items:center;gap:10px"><span id="{s}-err" role="status" style="font-size:12px"></span>'
            f'<button type="button" id="{s}-send" class="{s}-btn {s}-btn-primary" style="{bst}">'
            f'{_icon("send")} {esc(t["send"])}</button></span></div>')
    level = _level_line(s, card["level"], t) if card.get("level") else ""
    labels = {k: t[k] for k in ("implement", "selected", "select_all", "deselect_all", "sent",
                                "need_score", "no_send", "send_failed")}
    js = ("<script>(function(){"
          f"var S={_js_str(s)},K={_js_str(card['card_id'])},P={_js_str(PREFIX)},L={_js_str(labels)};"
          "var r=document.getElementById(S+'-root');if(!r)return;"
          "var sc=0,sent=false,sel={},A=S+'-btn-primary',B=S+'-btn-secondary';"
          "function on(b,x){b.classList.toggle(A,x);b.classList.toggle(B,!x);b.setAttribute('aria-pressed',x?'true':'false')}"
          "var err=r.querySelector('#'+S+'-err');"
          "function msg(m){err.textContent=m;err.className=m?S+'-role-danger':'';err.style.padding=m?'2px 8px':'0';err.style.borderRadius='999px'}"
          "var scb=r.querySelectorAll('.'+S+'-sc'),tg=r.querySelectorAll('.'+S+'-tg'),all=r.querySelector('.'+S+'-all');"
          "scb.forEach(function(b){b.onclick=function(){if(sent)return;sc=+b.dataset.v;scb.forEach(function(x){on(x,x===b)});msg('')}});"
          "function paint(){var n=0;tg.forEach(function(b){var x=!!sel[b.dataset.id];if(x)n++;on(b,x);b.textContent=x?L.selected:L.implement});"
          "if(all){var a=n===tg.length;on(all,a);all.textContent=a?L.deselect_all:L.select_all}}"
          "tg.forEach(function(b){b.onclick=function(){if(sent)return;var i=b.dataset.id;if(sel[i])delete sel[i];else sel[i]=1;paint()}});"
          "if(all)all.onclick=function(){if(sent)return;var a=Object.keys(sel).length===tg.length;sel={};"
          "if(!a)tg.forEach(function(b){sel[b.dataset.id]=1});paint()};"
          "r.querySelector('#'+S+'-send').onclick=function(){if(sent)return;if(!sc){msg(L.need_score);return}"
          "if(typeof sendPrompt!=='function'){msg(L.no_send);return}"
          "var f=r.querySelector('#'+S+'-tx').value.replace(/[\\r\\n\"]+/g,' ').trim().slice(0,500);"
          "var ids=[];tg.forEach(function(b){if(sel[b.dataset.id])ids.push(b.dataset.id)});"
          "try{sendPrompt(P+K+']\\nscore: '+sc+'\\nskills: '+(ids.join(',')||'none')+'\\nfriction: \"'+f+'\"')}"
          "catch(e){msg(L.send_failed);return}"
          "sent=true;this.textContent=L.sent;r.querySelectorAll('button,textarea').forEach(function(e){e.disabled=true});msg('')};"
          "})();</script>")
    heading = (f'<h2 style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);'
               f'white-space:nowrap;margin:-1px;padding:0;border:0">{esc(t["heading"])}</h2>')
    return "".join([
        heading, _style(s, card.get("accent") or DEFAULT_ACCENT),
        f'<div id="{s}-root" class="{s}-surface {s}-text {s}-border" style="width:100%;box-sizing:border-box;'
        f'border-width:1px;border-style:solid;border-radius:12px;overflow:hidden;'
        f'font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',sans-serif">',
        f'<div class="{s}-surface2" style="padding:14px 16px">{level}{head}{grid}{block}{send}</div></div>', js])


def main(argv):
    args = [a for a in argv if a != "--check"]
    src = args[0] if args else "-"
    try:
        card = json.load(sys.stdin) if src == "-" else json.load(open(src, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if "--check" in argv:
        found = check(card)
        print("\n".join(found) if found else "ok")
        return 1 if found else 0
    try:
        sys.stdout.write(render(card))
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
