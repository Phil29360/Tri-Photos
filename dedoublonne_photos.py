#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
dedoublonne_photos.py — Recherche et met de côté les doublons d'une bibliothèque de photos.

  1) Doublons exacts (même contenu binaire) détectés par taille + hachage SHA-256.
  2) Option --quasi-doublons : détecte aussi les photos similaires (recadrées,
     re-compressées, luminosité légèrement différente) via hachage perceptuel.

Sécurité :
  - Par défaut, aucun fichier n'est modifié (mode "rapport").
  - --apply : les doublons sont DÉPLACÉS vers <source>\_doublons (même arborescence).
    Ils ne sont jamais supprimés : vous viderez _doublons vous-même après vérification.
  - Dans chaque groupe, la copie conservée est de préférence celle dont le nom ne
    ressemble pas à une copie ("(copie)", "copy"...) et au chemin le plus court.

Exemples :
  python dedoublonne_photos.py E:\Images
  python dedoublonne_photos.py E:\Images --apply
  python dedoublonne_photos.py E:\Images --apply --quasi-doublons --seuil 8

Prérequis : Python 3.9+, puis :
  pip install pillow
  (numpy est requis uniquement pour --quasi-doublons : pip install numpy)
"""

import argparse
import hashlib
import shutil
import sys
from collections import defaultdict
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Module manquant. Installez :  pip install pillow")

Image.MAX_IMAGE_PIXELS = None  # certaines photos panoramiques dépassent la limite par défaut

EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".jfif"}


# ----------------------------------------------------------------- dédoublonnage

def hachage(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloc in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloc)
    return h.hexdigest()


def collecter(racine: Path, exclure: Path):
    return [p for p in racine.rglob("*")
            if p.is_file() and p.suffix.lower() in EXTENSIONS and exclure not in p.parents]


def est_copie(nom: str):
    return (1 if any(m in nom.lower() for m in ("copie", "copier", "copy", "duplic")) else 0,
            1 if "(" in nom else 0)


def trouver_doublons(fichiers, log):
    par_taille = defaultdict(list)
    for p in fichiers:
        par_taille[p.stat().st_size].append(p)

    par_hache = defaultdict(list)
    n = 0
    for taille, groupe in par_taille.items():
        if len(groupe) == 1:
            continue
        for p in groupe:
            par_hache[hachage(p)].append(p)
            n += 1
            if n % 500 == 0:
                log(f"   hachage : {n} fichiers en cours de comparaison...")

    groupes = [sorted(g, key=lambda p: (est_copie(p.name), len(p.parts), p.name))
               for g in par_hache.values() if len(g) > 1]
    return groupes


def quasi_doublons(fichiers, seuil, log):
    """Hachage perceptuel (dHash 64 bits) comparé en masse avec numpy. Peut être long."""
    try:
        import numpy as np
    except ImportError:
        sys.exit("Option --quasi-doublons : module numpy requis. Installez :  pip install numpy")

    haches, paths = [], []
    for i, p in enumerate(fichiers, 1):
        try:
            with Image.open(p) as im:
                h = im.convert("L").resize((9, 8)).tobytes()
            bits = []
            for y in range(8):
                for x in range(8):
                    bits.append(1 if h[y * 9 + x] > h[y * 9 + x + 1] else 0)
            haches.append(bits)
            paths.append(p)
        except Exception:
            pass
        if i % 500 == 0:
            log(f"   analyse visuelle : {i}/{len(fichiers)}...")
    if not haches:
        return []
    mat = np.array(haches, dtype=np.uint8)
    groupes = []
    deja_vus = set()
    for i in range(len(paths)):
        if i in deja_vus:
            continue
        deja_vus.add(i)
        dist = (mat[i] != mat[i + 1:]).sum(axis=1)
        proches = [j for j in np.nonzero(dist <= seuil)[0] + (i + 1) if j not in deja_vus]
        if proches:
            deja_vus.update(proches)
            groupes.append([paths[i]] + [paths[j] for j in proches])
    return groupes


def nom_unique(chemin: Path):
    if not chemin.exists():
        return chemin
    i = 1
    while True:
        c = chemin.with_name(f"{chemin.stem}-{i}{chemin.suffix}")
        if not c.exists():
            return c
        i += 1


# ------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Recherche et met de côté les doublons de photos.")
    ap.add_argument("source", type=Path, help=r"dossier à analyser, ex : E:\Images")
    ap.add_argument("--apply", action="store_true", help="déplacer réellement les doublons (sinon simple rapport)")
    ap.add_argument("--quasi-doublons", action="store_true", help="détection de photos similaires (lent)")
    ap.add_argument("--seuil", type=int, default=6, help="tolérance quasi-doublons (0-16, défaut 6)")
    args = ap.parse_args()

    src = args.source.resolve()
    if not src.is_dir():
        sys.exit(f"Source introuvable : {src}")
    doublons_dir = src / "_doublons"

    log = print
    fichiers = collecter(src, doublons_dir)
    taille_totale = sum(p.stat().st_size for p in fichiers)
    log(f"\n=== RECHERCHE DES DOUBLONS — {len(fichiers)} fichiers ({taille_totale / 1e9:.2f} Go) dans {src} ===")
    groupes = trouver_doublons(fichiers, log)

    if args.quasi_doublons:
        log("\nRecherche des quasi-doublons (photos similaires)... cela peut être long.")
        dupes_exact = {p for g in groupes for p in g[1:]}
        restants = [p for p in fichiers if p not in dupes_exact]
        groupes += [g for g in quasi_doublons(restants, args.seuil, log) if len(g) > 1]

    dupes = {p for g in groupes for p in g[1:]}
    gaspille = sum(p.stat().st_size for p in dupes)
    log(f"\n{len(groupes)} groupes de doublons — {len(dupes)} fichiers en double — {gaspille / 1e9:.2f} Go récupérables")

    for g in groupes:
        log("\nGroupe (conservé : " + str(g[0]) + "):")
        for p in g[1:]:
            cible = nom_unique(doublons_dir / p.relative_to(src))
            log(f"   doublon : {p}  ->  {cible}")
            if args.apply:
                cible.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(cible))

    if args.apply:
        log(f"\n{len(dupes)} doublons déplacés vers {doublons_dir}")
        log("NB : les doublons ne sont PAS supprimés ; videz _doublons après vérification.")
    else:
        log("\nMODE RAPPORT : rien n'a été modifié. Relancez avec --apply pour mettre les doublons de côté.")


if __name__ == "__main__":
    main()
