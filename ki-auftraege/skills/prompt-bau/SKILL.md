---
name: prompt-bau
description: "Baut aus einer groben Beschreibung einen fertigen, wiederverwendbaren Prompt mit Ziel, Kontext, Eingaben, Ergebnisformat und Prüfregeln. Einsetzen bei «bau mir einen Prompt», «schreib den Prompt für mich», «mach daraus eine Prompt-Vorlage», «wie müsste der Prompt aussehen». Nicht einsetzen, wenn die Person das Ergebnis selbst will und nicht den Prompt dafür."
license: Apache-2.0
---

# Prompt-Bau

Der Skill schreibt einen Prompt, den die Person in Claude, ChatGPT, Microsoft 365 Copilot oder Gemini einsetzen kann.

## Ablauf

1. Lies die Beschreibung. Fehlen Ziel, Empfänger oder Ergebnisformat, stelle höchstens zwei Fragen.
2. Schreibe den Prompt mit diesen Teilen:
   - **Ziel:** was am Ende vorliegt und wofür es gebraucht wird
   - **Kontext:** Ausgangslage, Empfänger, Rahmenbedingungen
   - **Eingaben:** welche Dateien oder Angaben die Person mitgibt
   - **Vorgehen:** nur die Schritte, die für das Ergebnis nötig sind
   - **Ergebnis:** Format, Länge, Sprache, Aufbau
   - **Regeln:** was die KI nicht tun darf und was sie bei fehlenden Angaben tut
3. Setze Platzhalter wie `{{THEMA}}` dort, wo sich der Inhalt bei jedem Einsatz ändert.
4. Prüfe den Prompt: Versteht ihn eine Person ohne Vorwissen? Ist jeder Satz nötig?

## Ausgabe

````
**Prompt**
```
[fertiger Prompt]
```

**Platzhalter**
- {{NAME}}: [was hier eingesetzt wird]
````

## Regeln

- Liefere den Prompt und nicht das Ergebnis.
- Nimm in den Prompt immer eine Regel für fehlende Angaben auf, zum Beispiel: «Fehlt eine Angabe, schreibe "nicht bekannt" und erfinde nichts.»
- Verwende keine Schreibweise, die nur auf einer Plattform funktioniert, ausser die Person verlangt es.
- Keine Passwörter, Zugangsdaten oder vertraulichen Personendaten in den Prompt schreiben.
- Wird derselbe Prompt regelmässig gebraucht, weise in einem Satz darauf hin, dass daraus ein eigener Agent Skill entstehen kann.
