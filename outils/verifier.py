#!/usr/bin/env python3
"""Vérifie docs/ après la construction.

    python3 outils/verifier.py [mots interdits…]

Contrôle : liens internes et ancres, identifiants uniques, images et boutons nommés, ordre des titres,
aucune ressource chargée ailleurs, adresse et source pour chaque chiffre, nombre exact de points dessinés,
absence des mots donnés en argument (pour l'anonymat) dans tous les fichiers du dépôt.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

RACINE = Path(__file__).resolve().parent.parent
DOCS = RACINE / "docs"
fautes = []


class Page(HTMLParser):
    def __init__(self, nom):
        super().__init__()
        self.nom, self.ids, self.liens, self.titres, self.points = nom, [], [], [], {}
        self.champ = self.cle = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.liens.append(a.get("href", ""))
        for cle in ("src", "srcset", "poster", "data"):
            if cle in a:
                self.ressource(a[cle])
        if tag == "link":
            self.ressource(a.get("href", ""))
        if re.fullmatch(r"h[1-6]", tag):
            self.titres.append(int(tag[1]))
        if tag == "script" and "src" not in a:
            fautes.append(f"{self.nom} : script dans la page")
        if "style" in a:
            fautes.append(f"{self.nom} : style dans la page")
        if tag == "div" and "champ" in a.get("class", "").split():
            self.champ = a["aria-label"]
        if tag == "svg":
            self.cle = None
            if self.champ and a.get("class") in ("grand", "petit"):
                self.cle = (self.champ, a["class"], len(self.points))
                self.points[self.cle] = 0
        if tag == "rect" and self.cle:
            pas = int(a["fill"].rstrip(")").rsplit("-", 1)[1])
            self.points[self.cle] += int(a["width"]) // pas * (int(a["height"]) // pas)

    def ressource(self, adresse):
        if re.match(r"(https?:)?//", adresse):
            fautes.append(f"{self.nom} : ressource extérieure {adresse}")
        elif not (DOCS / adresse).exists():
            fautes.append(f"{self.nom} : fichier absent {adresse}")


pages = {}
for f in sorted(DOCS.glob("*.html")):
    p = pages[f.name] = Page(f.name)
    p.feed(f.read_text("utf-8"))
    if re.search(r"\{\{|\}\}|<bloc>|<lecture>|<sommaire/>", f.read_text("utf-8")):
        fautes.append(f"{f.name} : macro non remplacée")
    for motif in sorted(set(re.findall(r"url\(#([\w-]+)\)", f.read_text("utf-8"))) - set(p.ids)):
        fautes.append(f"{f.name} : dessin sans motif {motif}")

externes = set()
for p in pages.values():
    doubles = {i for i in p.ids if p.ids.count(i) > 1}
    if doubles:
        fautes.append(f"{p.nom} : identifiants en double {doubles}")
    if p.titres.count(1) != 1 or any(b - a > 1 for a, b in zip(p.titres, p.titres[1:])):
        fautes.append(f"{p.nom} : ordre des titres {p.titres}")
    for lien in p.liens:
        if lien.startswith("https://"):
            externes.add(lien)
        elif lien.startswith("tel:"):
            pass
        elif lien.startswith("http:") or not lien:
            fautes.append(f"{p.nom} : lien douteux « {lien} »")
        else:
            fichier, _, ancre = lien.partition("#")
            cible = fichier or p.nom
            if not (DOCS / cible).exists():
                fautes.append(f"{p.nom} : lien cassé {lien}")
            elif ancre and unquote(ancre) not in pages[cible].ids:
                fautes.append(f"{p.nom} : ancre absente {lien}")
    # Un point par personne : la largeur de l'écran ne doit rien changer au compte.
    comptes = {}
    for (label, _, _), total in p.points.items():
        comptes.setdefault(label, set()).add(total)
    for label, totaux in comptes.items():
        annonce = re.match(r"([\d\u00a0]+) points", label)
        attendu = int(annonce.group(1).replace("\u00a0", "")) if annonce else None
        if len(totaux) != 1 or (attendu and totaux != {attendu}):
            fautes.append(f"{p.nom} : {totaux} points dessinés pour « {label[:60]} »")

for css in DOCS.glob("*.css"):
    for adresse in re.findall(r"url\(([^)]+)\)", css.read_text("utf-8")):
        if "//" in adresse or not (DOCS / adresse).exists():
            fautes.append(f"{css.name} : {adresse}")

registre = json.loads((DOCS / "chiffres.json").read_text("utf-8"))
for c in registre:
    if not c["adresse"].startswith("https://") or not all(c[k] for k in ("source", "publie", "periode", "certitude", "controle")):
        fautes.append(f"registre : {c['id']} incomplet")

for f in RACINE.rglob("*"):
    if f.is_file() and ".git" not in f.relative_to(RACINE).parts and f.suffix != ".woff2":
        texte = f.read_text("utf-8-sig", "replace").lower()
        for mot in sys.argv[1:]:
            if re.search(rf"\b{re.escape(mot.lower())}\b", texte):
                fautes.append(f"{f.relative_to(RACINE)} : contient « {mot} »")

champs = sum(len(p.points) for p in pages.values())
print(f"{len(pages)} pages, {len(registre)} chiffres, {len(externes)} sources liées, {champs} champs de points recomptés.")
if fautes:
    sys.exit("\n".join(fautes))
print("Aucune faute.")
