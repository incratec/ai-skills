# incratec Projektarbeit

Zwei Agent Skills auf Deutsch für Projektleitende. Sie bestehen nur aus Anweisungen.

| Skill | Zweck | Beispiel |
|---|---|---|
| `protokoll-aus-transkript` | Trennt Beschlüsse, Aufgaben, Informationen und Meinungen. | «Erstelle das Protokoll aus diesem Transkript.» |
| `projektrisiken-vorab` | Spielt durch, woran ein Vorhaben scheitern könnte. | «Was könnte bei diesem Projekt schiefgehen?» |

## Installation

Claude Code, Claude Desktop und Cowork:

```
/plugin marketplace add incratec/ai-skills
/plugin install projektarbeit@incratec
```

Als ZIP für Claude, Microsoft 365 Copilot, ChatGPT oder Gemini: `python3 scripts/build_zips.py` im Hauptordner ausführen, siehe [README](../README.md).

## Vertrauliche Daten

Die Skills senden nichts an andere Dienste. Der Inhalt eines Chats geht an den Anbieter der gewählten KI. Vor dem Einsatz mit Personendaten oder vertraulichen Unterlagen gelten die Regeln der eigenen Organisation.

## Lizenz

Apache License 2.0, siehe [LICENSE](LICENSE).
