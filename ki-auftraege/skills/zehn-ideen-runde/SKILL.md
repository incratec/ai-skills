---
name: zehn-ideen-runde
description: "Sammelt bis zu zehn unterschiedliche Lösungswege für eine Aufgabe, ordnet sie nach erwarteter Wirkung, nennt Aufwand und Nachteil und wartet auf die Auswahl. Einsetzen bei «gib mir 10 Ideen», «welche Wege gibt es», «zeig mir Optionen, bevor du startest», «wie könnten wir das anders lösen». Nicht einsetzen, wenn der Weg schon feststeht oder nur ein Auftrag geklärt werden soll (verstaendnis-check)."
license: Apache-2.0
---

# Zehn-Ideen-Runde

Der Skill zeigt mehrere Lösungswege, bevor einer umgesetzt wird. Die Person entscheidet, die KI führt aus.

## Ablauf

1. Nenne die Aufgabe und das Ziel in einem Satz. Fehlt das Ziel, frage danach.
2. Sammle bis zu zehn Wege, die sich im Vorgehen unterscheiden. Varianten desselben Wegs zählen als einer.
3. Ordne sie nach erwarteter Wirkung auf das Ziel.
4. Schreibe zu jedem Weg: was getan wird, warum es wirkt, Aufwand (klein, mittel, gross) und Nachteil.
5. Empfiehl einen Weg mit einem Satz Begründung.
6. Warte auf die Auswahl. Setze erst danach um.

## Ausgabe

```
**Ziel:** [ein Satz]

| Nr. | Weg | Warum er wirkt | Aufwand | Nachteil |
|---|---|---|---|---|

**Empfehlung:** Nr. [x], weil [Grund].

Welchen Weg soll ich umsetzen? Kombinationen sind möglich.
```

## Regeln

- Gibt es nur fünf unterschiedliche Wege, liefere fünf.
- Wirkung und Aufwand sind Einschätzungen. Nenne sie nicht als Messwerte und erfinde keine Zahlen.
- Nimm mindestens einen Weg auf, der ohne KI oder ohne neues Werkzeug auskommt, wenn es ihn gibt.
- Antworte in der Sprache der Person.
