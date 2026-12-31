# incratec KI-Aufträge

Vier Agent Skills auf Deutsch. Sie bestehen nur aus Anweisungen und brauchen weder Python noch Zugriff auf andere Systeme.

| Skill | Zweck | Beispiel |
|---|---|---|
| `verstaendnis-check` | Klärt einen Auftrag, bevor die Arbeit beginnt. | «Spiegle mir den Auftrag, bevor du startest.» |
| `zehn-ideen-runde` | Sammelt Lösungswege mit Aufwand und Nachteil. | «Gib mir 10 Ideen, wie wir das lösen könnten.» |
| `prompt-bau` | Schreibt einen wiederverwendbaren Prompt. | «Bau mir einen Prompt für den Wochenbericht.» |
| `antwort-pruefung` | Prüft Aussagen und zeigt, was nicht belegt ist. | «Prüf deine Antwort.» |

## Installation

Claude Code, Claude Desktop und Cowork:

```
/plugin marketplace add incratec/ai-skills
/plugin install ki-auftraege@incratec
```

Als ZIP für Claude, Microsoft 365 Copilot, ChatGPT oder Gemini: `python3 scripts/build_zips.py` im Hauptordner ausführen, siehe [README](../README.md).

## Vertrauliche Daten

Die Skills haben keinen eigenen Zugriff auf andere Dienste. `antwort-pruefung` nutzt die Websuche der KI, wenn sie eingeschaltet ist. Die Suchanfrage enthält nur öffentliche Fakten, bei vertraulichen Texten fragt der Skill vorher. Der Inhalt eines Chats geht an den Anbieter der gewählten KI. Vor dem Einsatz mit Personendaten oder vertraulichen Unterlagen gelten die Regeln der eigenen Organisation.

## Lizenz

Apache License 2.0, siehe [LICENSE](LICENSE).
