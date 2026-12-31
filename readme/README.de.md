<p align="center"><img src="../theme/icon.png" width="120" alt="YKWHex"></p>

# YKWHex - Spielstand-Editor für Yo-kai Watch 1, 2 und 3 (3DS)

[Andere Sprachen](../README.md)

Ein Spielstand-Editor für die Yo-kai-Watch-Spiele auf dem Nintendo 3DS. Er bearbeitet `game1.yw`: Geld, Inventar, Yo-kai, Medaillium und mehr.

> **Arbeite immer mit einer Kopie deines Spielstands.** Der Editor legt außerdem bei jedem Speichern eine Sicherung (`.bak_…`) an.

![Vorschau](apercu.png)

## Unterstützte Spiele
- **Yo-kai Watch**
- **Yo-kai Watch 2**: alle drei Versionen (Bony Spirits, Fleshy Souls, Psychic Specters)
- **Yo-kai Watch 3**: Tempura, Sushi, Sukiyaki und die Version USA / Europa

Im Spiel geprüft mit den europäischen Versionen (und der französischen Version von Spiel 3). Bei der japanischen Version von Spiel 2 wurden nur Geld und Gegenstände geprüft. Die US-Versionen und die japanischen Versionen von Spiel 1 und 3 wurden noch nicht im Spiel getestet.

## Installation
1. Installiere [Python](https://www.python.org/downloads/) 3.9 oder neuer.
2. Öffne ein Terminal und führe aus: `python -m pip install cryptography`
3. Lass alle Dateien des Pakets im selben Ordner.
4. Starte: `python ykwhex.py`

## Die `.exe` erstellen
Unter Windows doppelklickst du auf `build_exe.bat`. Das Programm liegt danach in `dist\YKWHex.exe` und läuft auch ohne Python.

## Bedienung
1. Wähle deine Datei `game1.yw` mit **Durchsuchen…**.
2. Klicke auf **Öffnen**. Der Editor erkennt das Spiel selbst; Spiel 1 und 3 öffnen sich in einem eigenen Fenster.
3. Nimm deine Änderungen in den Tabs vor.
4. Klicke auf **Speichern** und lege die Datei zurück in den Speicherordner des Spiels.

Das Programm gibt es in 8 Sprachen: Wähle deine unter **Sprache des Programms**. **Sprache der Namen** ändert getrennt davon die Sprache der Gegenstände und Yo-kai.

## Funktionen
| Funktion | Spiel 1 | Spiel 2 | Spiel 3 |
|---|:---:|:---:|:---:|
| Geld, Gegenstände, Ausrüstung | ✅ | ✅ | ✅ |
| Yo-kai: hinzufügen, löschen, Level, Werte, Angriffe | ✅ | ✅ | ✅ |
| Persönlichkeit | ✅ | ✅ | ✅ |
| Medaillium | ✅ | ✅ | ✅ |
| Wichtige Gegenstände | ✅ | ✅ | ✅ |
| Schwerter und Schilde (Blasters-Modus) | – | – | ✅ |
| Team in der Spielstandauswahl (`head.yw`) | – | ✅ | – |

## Gut zu wissen
- **Spielauswahl:** Bei Spiel 2 und 3 beschränkt die Liste **Spiel** das Hinzufügen auf den Inhalt deiner Version. In den Dateien von Spiel 3 haben Tempura und Sushi denselben Inhalt, Sukiyaki hat mehr, und die Version USA / Europa enthält alles.
- **Spiel 3:** `game1.yw` und `head.yw` gehören zusammen. Lass sie im selben Ordner und kopiere immer beide.
- **Wichtige Gegenstände:** Viele hängen mit der Geschichte zusammen. Wenn du einen löschst, kann eine Aufgabe blockiert werden.
- **Schwerter und Schilde:** Sie werden korrekt gespeichert, aber ihre Anzeige im Blasters-Modus wurde noch nicht geprüft.
- Die Listen enthalten nur Yo-kai, die man wirklich bekommen kann, ohne Bosse.

Ausführliche technische Hinweise (auf Französisch): [LISEZ-MOI.md](../LISEZ-MOI.md)

## Rechtliches
Inoffizielles Fanprojekt, nicht mit LEVEL-5 oder Nintendo verbunden. Es werden keine Spiele oder ROMs mitgeliefert.
