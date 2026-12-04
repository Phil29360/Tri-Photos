# Tri-Photos

Script Python pour **dédoublonner** et **classer** une grande bibliothèque de photos (testé sur ~32 Go / 18 000 fichiers).

## Ce que fait le script

1. **Phase 1 — Doublons**
   - Doublons *exacts* détectés par taille + hachage SHA-256 (rapide).
   - Option `--quasi-doublons` : détecte aussi les photos *similaires* (recadrées, re-compressées, luminosité légèrement différente) via un hachage perceptuel (dHash 64 bits comparé en masse avec numpy).
   - **Les doublons ne sont jamais supprimés** : ils sont déplacés vers un dossier `_doublons/` (même arborescence), à vider soi-même après vérification.

2. **Phase 2 — Classement**
   - Chaque photo est rangée dans `DESTINATION\AAAA\AAAA-MM-JJ\` à partir de la date EXIF (`DateTimeOriginal`), sinon de la date de modification du fichier.
   - Option `--lieux` : les photos géolocalisées (GPS EXIF) sont nommées par ville/pays via le géocodage inversé [OpenStreetMap/Nominatim](https://nominatim.org/) (cache local, 1 requête/s max, aucune photo n'est envoyée — uniquement les coordonnées).

Résultat type :

```
E:\Images_Triee\
├── 2022\
│   └── 2022-12-01\
├── 2023\
│   └── 2023-07-15_Paris-France\
└── _cache_geocode.json
```

## Installation

- [Python 3.9+](https://www.python.org/downloads/) (cocher « Add to PATH » sous Windows), puis :

```
pip install pillow numpy
```

## Utilisation

```
:: 1. Simulation — ne touche à rien, montre ce qui sera fait
python organise_photos.py E:\Images E:\Images_Triee

:: 2. Premier vrai passage EN COPIE : originaux intacts, vérification tranquille
python organise_photos.py E:\Images E:\Images_Triee --copier --apply --lieux

:: 3. Une fois satisfait : passage réel avec déplacement, puis videz E:\Images manuellement
python organise_photos.py E:\Images E:\Images_Triee --apply --lieux
```

Options :

| Option | Effet |
|---|---|
| `--apply` | Exécute réellement (sans elle : simple rapport, rien n'est modifié) |
| `--copier` | Copie au lieu de déplacer vers la destination triée |
| `--lieux` | Classement par lieu (GPS EXIF + OpenStreetMap) |
| `--quasi-doublons` | Détection des photos similaires (plus lent) |
| `--seuil N` | Tolérance des quasi-doublons (0–16, défaut 6) |

## Bon à savoir

- En mode rapport (défaut), le script affiche tout le plan sans toucher au disque : toujours commencer par là.
- Dans chaque groupe de doublons, la copie conservée est de préférence celle dont le nom ne ressemble pas à une copie (`(copie)`, `copy`…) et au chemin le plus court ; le choix est affiché.
- Photos sans date EXIF (scans, exports de messagerie) : repli sur la date de modification du fichier, parfois approximative.
- Photos sans GPS : classées par date uniquement.
- Formats gérés : jpg, jpeg, png, gif, bmp, webp, tif, tiff, jfif.
