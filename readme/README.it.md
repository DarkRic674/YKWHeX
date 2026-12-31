<p align="center"><img src="../theme/icon.png" width="120" alt="YKWHex"></p>

# YKWHex - Editor di salvataggi per Yo-kai Watch 1, 2 e 3 (3DS)

[Altre lingue](../README.md)

Un editor di salvataggi per i giochi Yo-kai Watch per Nintendo 3DS. Modifica `game1.yw`: denaro, inventario, Yo-kai, Medaglium e altro.

> **Lavora sempre su una copia del salvataggio.** L'editor crea anche una copia di sicurezza (`.bak_…`) a ogni salvataggio.

![Anteprima](apercu.png)

## Giochi supportati
- **Yo-kai Watch**
- **Yo-kai Watch 2**: Spiritossi, Polpanime e Psicospettri
- **Yo-kai Watch 3**: Tempura, Sushi, Sukiyaki e la versione USA / Europa

Verificato nel gioco con le versioni europee (e la versione francese del gioco 3). Nella versione giapponese del gioco 2 sono stati verificati solo il denaro e gli oggetti. Le versioni USA e quelle giapponesi dei giochi 1 e 3 non sono state provate nel gioco.

## Installazione
1. Installa [Python](https://www.python.org/downloads/) 3.9 o successivo.
2. Apri un terminale ed esegui: `python -m pip install cryptography`
3. Tieni tutti i file del pacchetto nella stessa cartella.
4. Esegui: `python ykwhex.py`

## Creare il file `.exe`
Su Windows, fai doppio clic su `build_exe.bat`. Il programma si troverà in `dist\YKWHex.exe` e funziona senza installare Python.

## Utilizzo
1. Scegli il file `game1.yw` con **Sfoglia…**.
2. Fai clic su **Apri**. L'editor riconosce il gioco da solo; i giochi 1 e 3 si aprono in una finestra propria.
3. Fai le modifiche nelle schede.
4. Fai clic su **Salva**, poi rimetti il file nella cartella di salvataggio del gioco.

L'applicazione è disponibile in 8 lingue: scegli la tua in **Lingua dell'applicazione**. **Lingua dei nomi** cambia separatamente la lingua degli oggetti e degli Yo-kai.

## Funzioni
| Funzione | Gioco 1 | Gioco 2 | Gioco 3 |
|---|:---:|:---:|:---:|
| Denaro, oggetti, equipaggiamento | ✅ | ✅ | ✅ |
| Yo-kai: aggiunta, eliminazione, livello, statistiche, attacchi | ✅ | ✅ | ✅ |
| Personalità | ✅ | ✅ | ✅ |
| Medaglium | ✅ | ✅ | ✅ |
| Oggetti importanti | ✅ | ✅ | ✅ |
| Spade e scudi (modalità Blasters) | – | – | ✅ |
| Squadra mostrata nella scelta del salvataggio (`head.yw`) | – | ✅ | – |

## Da sapere
- **Scelta del gioco:** per i giochi 2 e 3, l'elenco **Gioco** limita le aggiunte al contenuto della tua versione. Nei file del gioco 3, Tempura e Sushi hanno lo stesso contenuto, Sukiyaki ne ha di più e la versione USA / Europa contiene tutto.
- **Gioco 3:** `game1.yw` e `head.yw` vanno sempre insieme. Tienili nella stessa cartella e copia sempre entrambi.
- **Oggetti importanti:** molti sono legati alla storia. Eliminarne uno può bloccare una missione.
- **Spade e scudi:** vengono salvati correttamente, ma non è ancora stato verificato come appaiono nella modalità Blasters.
- Gli elenchi contengono solo gli Yo-kai che si possono ottenere, senza boss.

Note tecniche dettagliate (in francese): [LISEZ-MOI.md](../LISEZ-MOI.md)

## Note legali
Progetto amatoriale non ufficiale, senza legami con LEVEL-5 o Nintendo. Nessun gioco e nessuna ROM sono inclusi.
