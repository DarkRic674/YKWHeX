<p align="center"><img src="../theme/icon.png" width="120" alt="YKWHex"></p>

# YKWHex - Éditeur de sauvegarde Yo-kai Watch 1, 2 et 3 (3DS)

[Autres langues](../README.md)

Un éditeur de sauvegarde pour les jeux Yo-kai Watch de la Nintendo 3DS. Il modifie `game1.yw` : argent, inventaire, Yo-kai, Médaillium et plus encore.

> **Travaille toujours sur une copie de ta sauvegarde.** L'éditeur crée aussi une copie de secours (`.bak_…`) à chaque enregistrement.

![Aperçu](apercu.png)

## Jeux pris en charge
- **Yo-kai Watch**
- **Yo-kai Watch 2** : Esprits farceurs, Fantômes bouffis et Spectres psychiques
- **Yo-kai Watch 3** : Tempura, Sushi, Sukiyaki et version USA / Europe

Vérifié en jeu sur les versions européennes (et la version France du jeu 3). Pour le jeu 2 japonais, seuls l'argent et les objets ont été vérifiés. Les versions USA et les versions japonaises des jeux 1 et 3 n'ont pas été essayées en jeu.

## Installation
1. Installe [Python](https://www.python.org/downloads/) 3.9 ou plus récent.
2. Ouvre un terminal et lance : `python -m pip install cryptography`
3. Garde tous les fichiers du paquet dans le même dossier.
4. Lance : `python ykwhex.py`

## Créer le programme `.exe`
Sous Windows, double-clique sur `build_exe.bat`. Le programme se trouve ensuite dans `dist\YKWHex.exe` et fonctionne sans installer Python.

## Utilisation
1. Choisis ton fichier `game1.yw` avec **Parcourir…**
2. Clique sur **Ouvrir**. L'éditeur reconnaît le jeu tout seul ; les jeux 1 et 3 s'ouvrent dans leur propre fenêtre.
3. Fais tes modifications dans les onglets.
4. Clique sur **Enregistrer**, puis remets le fichier dans le dossier de sauvegarde du jeu.

L'application existe en 8 langues : choisis la tienne dans **Langue de l'application**. **Langue des noms** change séparément la langue des objets et des Yo-kai.

## Fonctions
| Fonction | Jeu 1 | Jeu 2 | Jeu 3 |
|---|:---:|:---:|:---:|
| Argent, objets, équipements | ✅ | ✅ | ✅ |
| Yo-kai : ajout, suppression, niveau, stats, attaques | ✅ | ✅ | ✅ |
| Personnalité | ✅ | ✅ | ✅ |
| Médaillium | ✅ | ✅ | ✅ |
| Objets importants | ✅ | ✅ | ✅ |
| Épées et boucliers (mode Blasters) | – | – | ✅ |
| Équipe affichée au choix de la sauvegarde (`head.yw`) | – | ✅ | – |

## À savoir
- **Choix du jeu :** pour les jeux 2 et 3, la liste **Jeu** limite les ajouts au contenu de ta version. Dans les fichiers du jeu 3, Tempura et Sushi ont le même contenu, Sukiyaki en a plus, et la version USA / Europe contient tout.
- **Jeu 3 :** `game1.yw` et `head.yw` vont toujours ensemble. Garde-les dans le même dossier et copie toujours les deux.
- **Objets importants :** beaucoup sont liés à l'histoire. En supprimer un peut bloquer une quête.
- **Épées et boucliers :** ils sont enregistrés correctement, mais leur affichage dans le mode Blasters n'a pas encore été vérifié.
- Les listes d'ajout contiennent seulement les Yo-kai qu'on peut obtenir, sans les boss.

Notes techniques détaillées : [LISEZ-MOI.md](../LISEZ-MOI.md)

## Mentions
Projet de fan non officiel, sans lien avec LEVEL-5 ni Nintendo. Aucun jeu ni aucune ROM n'est fourni.
