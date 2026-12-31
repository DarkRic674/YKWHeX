<p align="center"><img src="../theme/icon.png" width="120" alt="YKWHex"></p>

# YKWHex - Save-editor voor Yo-kai Watch 1, 2 en 3 (3DS)

[Andere talen](../README.md)

Een save-editor voor de Yo-kai Watch-spellen op de Nintendo 3DS. Hij bewerkt `game1.yw`: geld, inventaris, Yo-kai, Medallium en meer.

> **Werk altijd met een kopie van je save.** De editor maakt bij elke keer opslaan ook een reservekopie (`.bak_…`).

![Voorbeeld](apercu.png)

## Ondersteunde spellen
- **Yo-kai Watch**
- **Yo-kai Watch 2**: alle drie de versies (Bony Spirits, Fleshy Souls, Psychic Specters)
- **Yo-kai Watch 3**: Tempura, Sushi, Sukiyaki en de versie VS / Europa

In het spel gecontroleerd met de Europese versies (en de Franse versie van spel 3). Bij de Japanse versie van spel 2 zijn alleen geld en voorwerpen gecontroleerd. De Amerikaanse versies en de Japanse versies van spel 1 en 3 zijn niet in het spel getest.

## Installatie
1. Installeer [Python](https://www.python.org/downloads/) 3.9 of nieuwer.
2. Open een terminal en voer uit: `python -m pip install cryptography`
3. Bewaar alle bestanden van het pakket in dezelfde map.
4. Start: `python ykwhex.py`

## De `.exe` maken
Dubbelklik in Windows op `build_exe.bat`. Het programma staat daarna in `dist\YKWHex.exe` en werkt zonder Python te installeren.

## Gebruik
1. Kies je bestand `game1.yw` met **Bladeren…**.
2. Klik op **Openen**. De editor herkent het spel zelf; spel 1 en 3 openen in een eigen venster.
3. Breng je wijzigingen aan in de tabbladen.
4. Klik op **Opslaan** en zet het bestand terug in de savemap van het spel.

Het programma is er in 8 talen: kies de jouwe bij **Taal van het programma**. **Taal van de namen** verandert apart de taal van voorwerpen en Yo-kai. Nederlandse namen zijn er alleen voor spel 2.

## Functies
| Functie | Spel 1 | Spel 2 | Spel 3 |
|---|:---:|:---:|:---:|
| Geld, voorwerpen, uitrusting | ✅ | ✅ | ✅ |
| Yo-kai: toevoegen, verwijderen, level, statistieken, aanvallen | ✅ | ✅ | ✅ |
| Persoonlijkheid | ✅ | ✅ | ✅ |
| Medallium | ✅ | ✅ | ✅ |
| Belangrijke voorwerpen | ✅ | ✅ | ✅ |
| Zwaarden en schilden (Blasters-modus) | – | – | ✅ |
| Team in het keuzescherm voor saves (`head.yw`) | – | ✅ | – |

## Goed om te weten
- **Spelkeuze:** bij spel 2 en 3 beperkt de lijst **Spel** wat je kunt toevoegen tot de inhoud van je versie. In de bestanden van spel 3 hebben Tempura en Sushi dezelfde inhoud, heeft Sukiyaki meer en bevat de versie VS / Europa alles.
- **Spel 3:** `game1.yw` en `head.yw` horen bij elkaar. Bewaar ze in dezelfde map en kopieer ze altijd allebei.
- **Belangrijke voorwerpen:** veel ervan horen bij het verhaal. Er een verwijderen kan een missie blokkeren.
- **Zwaarden en schilden:** ze worden goed opgeslagen, maar hoe ze in de Blasters-modus verschijnen is nog niet gecontroleerd.
- De lijsten bevatten alleen Yo-kai die je echt kunt krijgen, zonder bazen.

Uitgebreide technische notities (in het Frans): [LISEZ-MOI.md](../LISEZ-MOI.md)

## Juridisch
Onofficieel fanproject, niet verbonden met LEVEL-5 of Nintendo. Er worden geen spellen of ROM's meegeleverd.
