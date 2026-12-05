# Tri-Photos

Script Python pour **rechercher et mettre de côté les doublons** d'une grande bibliothèque de photos (testé sur ~32 Go / 18 000 fichiers, jpg / jpeg / png et plus).

## Ce que fait le script

- **Doublons exacts** (même contenu binaire) détectés par taille + hachage SHA-256 — rapide.
- Option `--quasi-doublons` : détecte aussi les photos *similaires* (recadrées, re-compressées, luminosité légèrement différente) via un hachage perceptuel (dHash 64 bits comparé en masse avec numpy) — plus lent.
- **Les doublons ne sont jamais supprimés** : ils sont déplacés vers un dossier `_doublons/` (même arborescence), à vider soi-même après vérification.
- Dans chaque groupe, la copie conservée est de préférence celle dont le nom ne ressemble pas à une copie (`(copie)`, `copy`…) et au chemin le plus court ; le choix est affiché.

## Installation

1. Installez [Python 3.9+](https://www.python.org/downloads/) (cocher « Add to PATH » sous Windows), puis dans une invite de commandes :

```
pip install pillow
```

(`numpy` n'est utile que pour l'option `--quasi-doublons` : `pip install numpy`)

2. Placez l'application où vous voulez, par exemple `D:\Tri-Photos` :

```
git clone https://github.com/Phil29360/Tri-Photos.git D:\Tri-Photos
```

Le travail s'effectue sur le disque des photos (par ex. `E:`) — l'emplacement de l'application n'a aucune importance.

## Utilisation simplifiée (lanceurs Windows)

Double-cliquez simplement sur les fichiers `.bat` situés dans `D:\Tri-Photos`, dans l'ordre :

| Lanceur | Rôle |
|---|---|
| `0-installer-dependances.bat` | Installe pillow et numpy (utilise `python -m pip`, contourne le blocage de `pip.exe`) |
| `1-simulation.bat` | Rapport complet sans rien modifier : liste des doublons, volume récupérable |
| `2-supprimer-doublons.bat` | Met les doublons de côté dans `E:\Images\_doublons` (après confirmation) |

Dans chaque `.bat`, la section `CONFIGURATION` en tête de fichier permet de changer le dossier analysé :

```bat
set SOURCE=E:\Images
```

## Utilisation en ligne de commande

```
:: 1. Simulation — ne touche à rien, montre les doublons trouvés
python dedoublonne_photos.py E:\Images

:: 2. Met les doublons de côté (déplacement vers E:\Images\_doublons)
python dedoublonne_photos.py E:\Images --apply

:: 3. En plus : chercher les photos similaires (plus lent)
python dedoublonne_photos.py E:\Images --apply --quasi-doublons
```

Options :

| Option | Effet |
|---|---|
| `--apply` | Déplace réellement les doublons (sans elle : simple rapport, rien n'est modifié) |
| `--quasi-doublons` | Détection des photos similaires (plus lent, requiert numpy) |
| `--seuil N` | Tolérance des quasi-doublons (0–16, défaut 6) |

## Bon à savoir

- Toujours commencer par la simulation (mode rapport) : elle affiche tout sans toucher au disque.
- Après l'étape 2, vérifiez `E:\Images\_doublons` avant de le vider définitivement.
- Relancer le script ne détecte plus rien de nouveau : c'est normal, les doublons ont été mis de côté.
- Formats gérés : jpg, jpeg, png (ainsi que gif, bmp, webp, tif, tiff, jfif).
