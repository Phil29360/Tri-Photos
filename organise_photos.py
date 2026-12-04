#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
organise_photos.py — Dédoublonne et classe une bibliothèque de photos.

Deux phases :
  1) Dédoublonnage exact (même contenu binaire) via taille + hachage SHA-256.
     Optionnel : détection de quasi-doublons (photos similaires) via hachage perceptuel.
  2) Classement par date (EXIF, sinon date fichier) et, en option, par lieu
     (GPS EXIF + géocodage inversé OpenStreetMap, avec cache local).

Sécurité :
  - Par défaut, aucun fichier n'est modifié (mode "rapport").
  - --apply : déplace réellement les fichiers.
  - Les doublons ne sont jamais supprimés : ils sont déplacés vers un dossier
    "_doublons" (vous pourrez le vider vous-même après vérification).

Exemples :
  python organise_photos.py E:\Images E:\Images_Triee --rapport
  python organise_photos.py E:\Images E:\Images_Triee --apply --lieux
  python organise_photos.py E:\Images E:\Images_Triee --apply --quasi-doublons --seuil 8

Prérequis : Python 3.9+, puis :
  pip install pillow numpy
"""

import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, UnidentifiedImageError
except ImportError:
    sys.exit("Modules manquants. Installez :  pip install pillow numpy")

Image.MAX_IMAGE_PIXELS = None  # certaines photos panoramiques dépassent la limite par défaut

EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".jfif"}

# ---------------------------------------------------------------- EXIF helpers

TAG_DATETIME_ORIGINAL = 36867
TAG_DATETIME = 306
TAG_GPS = 34853
GPS_LAT_REF, GPS_LAT = 1, 2
GPS_LON_REF, GPS_LON = 3, 4


def _dms_to_deg(dms):
    d, m, s = dms
    return float(d) + float(m) / 60.0 + float(s) / 3600.0


def exif_date(path: Path):
    try:
        with Image.open(path) as im:
            exif = im.getexif()
        raw = exif.get(TAG_DATETIME_ORIGINAL) or exif.get(TAG_DATETIME)
        if raw:
            return datetime.strptime(str(raw).strip(), "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return None


def exif_gps(path: Path):
    try:
        with Image.open(path) as im:
            exif = im.getexif()
        gps = exif.get_ifd(TAG_GPS)
        if not gps or GPS_LAT not in gps or GPS_LON not in gps:
            return None
        lat = _dms_to_deg(gps[GPS_LAT])
        if str(gps.get(GPS_LAT_REF, "N")).upper() in ("S", "W"):
            lat = -lat
        lon = _dms_to_deg(gps[GPS_LON])
        if str(gps.get(GPS_LON_REF, "E")).upper() in ("S", "W"):
            lon = -lon
        if lat == 0.0 and lon == 0.0:
            return None
        return lat, lon
    except Exception:
        return None


# ------------------------------------------------------------- géocodage inversé

class Geocoder:
    """Géocodage inversé via Nominatim (OpenStreetMap), 1 req/s max, avec cache."""

    def __init__(self, cache_path: Path, actif: bool):
        self.cache_path = cache_path
        self.actif = actif
        try:
            self.cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            self.cache = {}

    def lieu(self, coords):
        if coords is None:
            return None
        lat, lon = coords
        cle = f"{lat:.4f},{lon:.4f}"
        if cle in self.cache:
            return self.cache[cle]
        if not self.actif:
            return None
        url = ("https://nominatim.openstreetmap.org/reverse?format=json&zoom=14"
               "&accept-language=fr&lat=" + urllib.parse.quote(f"{lat:.6f}")
               + "&lon=" + urllib.parse.quote(f"{lon:.6f}"))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "organise-photos/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            addr = data.get("address", {})
            nom = (addr.get("city") or addr.get("town") or addr.get("village")
                   or addr.get("municipality") or addr.get("county") or "")
            pays = addr.get("country", "")
            lieu = f"{nom}_{pays}" if nom and pays else (nom or pays or None)
        except Exception:
            time.sleep(3)
            lieu = None
        lieu = "".join(c if c.isalnum() or c in "-_ " else "" for c in (lieu or "")).strip().replace(" ", "-") or None
        self.cache[cle] = lieu
        time.sleep(1.1)  # limite imposée par Nominatim
        return lieu

    def sauver(self):
        if not self.cache:
            return
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, ensure_ascii=False, indent=1), encoding="utf-8")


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


def est_copie(nom: str):
    return (1 if any(m in nom.lower() for m in ("copie", "copier", "copy", "duplic")) else 0,
            1 if "(" in nom else 0)


def quasi_doublons(fichiers, seuil, log):
    """Hachage perceptuel (dHash 64 bits) comparé en masse avec numpy. Peut être long."""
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
            log(f"   pHash : {i}/{len(fichiers)}...")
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


# -------------------------------------------------------------------- classement

def nom_propre(texte: str):
    nom = "".join(c if c.isalnum() or c in "-_ " else "" for c in texte).strip().replace(" ", "-")
    return nom or None


def chemin_cible(photo: Path, dest: Path, geocoder, mode_lieux: bool, dossier_source: str = ""):
    date = exif_date(photo)
    if date is None:
        st = photo.stat()
        date = datetime.fromtimestamp(st.st_mtime)
    nom_dossier = date.strftime("%Y-%m-%d")
    lieu = geocoder.lieu(exif_gps(photo)) if mode_lieux else None
    if lieu is None and dossier_source:
        lieu = nom_propre(dossier_source)
    if lieu:
        nom_dossier += "_" + lieu
    return dest / date.strftime("%Y") / nom_dossier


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
    ap = argparse.ArgumentParser(description="Dédoublonne et classe des photos.")
    ap.add_argument("source", type=Path, help=r"ex : E:\Images")
    ap.add_argument("destination", type=Path, help=r"ex : E:\Images_Triee")
    ap.add_argument("--apply", action="store_true", help="exécuter réellement (sinon simple rapport)")
    ap.add_argument("--lieux", action="store_true", help="classement par lieu (GPS + OpenStreetMap)")
    ap.add_argument("--dossiers-originaux", action="store_true",
                    help="sans lieu GPS, utilise le nom du dossier d'origine (ex : Bretagne)")
    ap.add_argument("--quasi-doublons", action="store_true", help="détection de photos similaires (lent)")
    ap.add_argument("--seuil", type=int, default=6, help="tolérance quasi-doublons (0-16, défaut 6)")
    ap.add_argument("--copier", action="store_true", help="copier au lieu de déplacer vers la destination triée")
    args = ap.parse_args()

    src, dst = args.source.resolve(), args.destination.resolve()
    if not src.is_dir():
        sys.exit(f"Source introuvable : {src}")
    if src == dst or dst.is_relative_to(src):
        sys.exit("La destination doit être EN DEHORS du dossier source.")
    doublons_dir = src / "_doublons"

    log = print
    fichiers = collecter(src, doublons_dir)
    log(f"\n=== PHASE 1 : DOUBLONS — {len(fichiers)} fichiers analysés dans {src} ===")
    groupes = trouver_doublons(fichiers, log)

    gaspille = 0
    for g in groupes:
        gaspille += sum(p.stat().st_size for p in g[1:])
    log(f"{len(groupes)} groupes de doublons exacts — {gaspille / 1e9:.2f} Go récupérables")

    dupes = {p for g in groupes for p in g[1:]}
    if args.quasi_doublons:
        log("\nDétection des quasi-doublons (photos similaires)... cela peut être long.")
        restants_avant = [p for p in fichiers if p not in dupes]
        qgroupes = [g for g in quasi_doublons(restants_avant, args.seuil, log) if len(g) > 1]
        log(f"{len(qgroupes)} groupes de quasi-doublons supplémentaires")
        groupes += qgroupes
        dupes = {p for g in groupes for p in g[1:]}

    deplaces = 0
    for g in groupes:
        log("\nGroupe (conservé : " + str(g[0]) + "):")
        for p in g[1:]:
            cible = nom_unique(doublons_dir / p.relative_to(src))
            log(f"   doublon : {p}  ->  {cible}")
            if args.apply:
                cible.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(cible))
                deplaces += 1
    if deplaces:
        log(f"\n{deplaces} doublons déplacés vers {doublons_dir}")
    log("NB : les doublons ne sont PAS supprimés ; videz _doublons après vérification.")

    log(f"\n=== PHASE 2 : CLASSEMENT PAR DATE{' / LIEU' if args.lieux else ''}"
        f"{' + DOSSIERS ORIGINAUX' if args.dossiers_originaux else ''} ===")
    restants = [p for p in collecter(src, doublons_dir) if p not in dupes]
    geocoder = Geocoder(dst / "_cache_geocode.json", actif=args.lieux)

    n_ok, n_err = 0, 0
    for i, p in enumerate(restants, 1):
        try:
            dossier_source = "" if p.parent == src else p.parent.name
            cible = chemin_cible(p, dst, geocoder, args.lieux, dossier_source)
            final = nom_unique(cible / p.name)
            log(f"{p.name}  ->  {final.relative_to(dst)}")
            if args.apply:
                final.parent.mkdir(parents=True, exist_ok=True)
                if args.copier:
                    shutil.copy2(str(p), str(final))
                else:
                    shutil.move(str(p), str(final))
            n_ok += 1
        except Exception as e:
            log(f"ERREUR sur {p} : {e}")
            n_err += 1
        if i % 500 == 0:
            geocoder.sauver()
            log(f"--- {i}/{len(restants)} traités ---")

    geocoder.sauver()
    log(f"\nTerminé : {n_ok} photos classées{' (COPIE, originaux intacts)' if args.copier and args.apply else ''}, {n_err} erreurs.")
    if not args.apply:
        log("\nMODE RAPPORT : rien n'a été modifié. Relancez avec --apply pour exécuter.")
        log("Conseil : testez d'abord avec --copier --apply pour garder les originaux.")


if __name__ == "__main__":
    main()
