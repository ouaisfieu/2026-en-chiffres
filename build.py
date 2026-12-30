#!/usr/bin/env python3
"""Construit le site dans docs/ à partir de data/ et src/.

Aucune dépendance : la bibliothèque standard de Python suffit.
    python3 build.py

Dans les pages (src/pages/*.html) :
    {{id}}            la valeur du chiffre, liée à sa fiche ; sa note va en marge
    {{id|texte}}      même chose, avec un autre texte que la valeur
    {{!nom args}}     une figure ou un calcul (fonctions FIGURES plus bas)
    <bloc>…</bloc>    un passage : le texte, et en marge les notes des chiffres cités
    <lecture>…</lecture>   ce que l'auteur en déduit, dans un autre caractère que les faits
    <sommaire/>       la liste des titres h2 de la page qui ont un identifiant
"""
import csv
import html
import json
import re
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
SRC, SORTIE = RACINE / "src", RACINE / "docs"

NOM = "2026, compté en personnes"
DATE = "30 décembre 2026"
DEPOT = "https://github.com/ouaisfieu/2026-en-chiffres"
PAGES = [
    ("index.html", "L’année"),
    ("mois.html", "Mois par mois"),
    ("dossiers.html", "Dossiers"),
    ("analyse.html", "Analyse"),
    ("prevu.html", "Prévu, arrivé"),
    ("ici.html", "Belgique et France"),
    ("points.html", "Un point, une personne"),
    ("ecarts.html", "Entre deux chiffres"),
    ("chiffres.html", "Tous les chiffres"),
    ("methode.html", "Méthode"),
]
# Les dossiers, dans l'ordre de lecture : fichier, titre, ce qu'on y trouve.
DOSSIERS = [
    ("d-guerres.html", "Tuer de plus loin", "Les drones, quatre guerres peu regardées, les morts sans procès, les soldats, les ogives."),
    ("d-sahel.html", "Au Sahel", "Burkina Faso, Mali, Niger : ceux qui partent, ceux qui tuent, et des morts que personne ne compte bien."),
    ("d-exil.html", "Loin de chez soi", "Où vivent les déplacés, ce que cache le mot « retour », et les portes qui se ferment."),
    ("d-sante.html", "Les morts ordinaires", "De quoi l’on meurt vraiment, et l’argent qui empêchait une partie de ces morts."),
    ("d-manger.html", "Manger, boire, respirer", "Le prix d’une assiette, une eau dont on soit sûr, l’air qu’on ne choisit pas."),
    ("d-argent.html", "Finir le mois", "Les prix, les factures, le loyer, le travail qui manque et l’argent qui ne manque pas à tous."),
    ("d-travail.html", "Mourir au travail", "Un incendie à Bruxelles, un toit en plein soleil, et des morts absents des statistiques."),
    ("d-grandir.html", "Grandir", "Survivre à cinq ans, aller à l’école ou au travail, avoir quinze ans devant un écran."),
    ("d-ages.html", "Naître moins, vivre plus", "Combien de temps on vit, les enfants que l’on voudrait, et qui s’occupera des plus vieux."),
    ("d-femmes.html", "Une moitié de l’humanité", "Le travail gratuit, le corps, la guerre, et les tables où l’on décide sans elles."),
    ("d-handicap.html", "Vivre avec un handicap", "La guerre quand on ne peut pas courir, l’attente d’une prothèse ou d’une place, et ce qui s’adapte."),
    ("d-moral.html", "Aller mal, aller mieux", "La santé mentale, le suicide, la solitude, et ce qui tient les gens."),
    ("d-voix.html", "Dire non", "Voter, écrire, manifester, et ce que cela coûte quand un pouvoir ne le supporte pas."),
    ("d-prison.html", "Derrière les murs", "Dormir par terre, attendre un jugement, vieillir en cellule, et ce que l’on tente d’autre."),
    ("d-climat.html", "Avoir chaud ensemble", "Une planète plus chaude vue d’en bas : qui en meurt, qui la chauffe, ce qui marche."),
]
CERTITUDE = {
    "compte": ("Compté", "Vérifié cas par cas. C’est un minimum : on ne compte que ce qu’on a pu voir."),
    "declare": ("Déclaré", "Annoncé par une administration ou par une partie au conflit, d’après ses propres registres."),
    "estime": ("Estimé", "Déduit d’une enquête, d’un échantillon ou d’un écart à la normale. Il y a une marge d’erreur."),
    "modele": ("Projeté", "Calculé d’avance par un modèle. Personne n’a encore été compté."),
}
CONTROLE = {
    "source": "Lu à la source",
    "presse": "Lu dans un article qui cite la source",
    "corpus": "Repris des documents de départ, pas recontrôlé",
}
THEMES = {
    "disparus": "Disparaître", "tuer": "Être tué", "fuir": "Fuir", "faim": "Avoir faim",
    "soigner": "Tomber malade, guérir", "chaud": "Avoir chaud, avoir froid", "travailler": "Travailler",
    "posseder": "Posséder", "habiter": "Avoir un chez-soi", "parler": "Apprendre et parler",
    "tenir": "Tenir", "naitre": "Naître", "ici": "Belgique et France", "comprendre": "Comprendre",
    "eau": "Manger, boire, respirer", "grandir": "Grandir", "ages": "Naître moins, vivre plus", "argent": "Finir le mois", "femmes": "Une moitié de l’humanité",
    "handicap": "Vivre avec un handicap", "sahel": "Au Sahel",
    "prison": "Derrière les murs", "metier": "Mourir au travail", "moral": "Aller mal, aller mieux", "climat": "Avoir chaud ensemble", "mois": "Mois par mois", "prevu": "Prévu, arrivé",
}

FINE, INSEC = "\u202f", "\u00a0"
MOIS = "janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre"


def typo(texte):
    """Espaces insécables et apostrophes françaises, sans toucher aux balises."""
    morceaux = re.split(r"(<[^>]+>)", texte)
    for i, m in enumerate(morceaux):
        if m.startswith("<"):
            continue
        m = m.replace("'", "’")
        m = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", INSEC, m)
        m = re.sub(r"(?<=\d) (?=(?:%s)\b)" % MOIS, INSEC, m)
        m = re.sub(r" (?=[;!?])", FINE, m)
        m = re.sub(r" (?=[:%€])", INSEC, m)
        m = m.replace("« ", "«" + INSEC).replace(" »", INSEC + "»")
        m = re.sub(r"(?<=\d) (?=(millions?|milliards?|ans|points|pays|dollars|°C|personnes|euros)\b)", INSEC, m)
        morceaux[i] = m
    return "".join(morceaux)


def ech(texte):
    return html.escape(texte, quote=True)


def charger():
    chiffres, themes = {}, []
    for groupe in json.loads((RACINE / "data/chiffres.json").read_text("utf-8")):
        themes.append((groupe["theme"], [c["id"] for c in groupe["chiffres"]]))
        for c in groupe["chiffres"]:
            for cle in "id v q p t s u d c".split():
                if not c.get(cle):
                    sys.exit(f"Chiffre incomplet : {c.get('id')} ({cle})")
            if c["id"] in chiffres:
                sys.exit(f"Chiffre en double : {c['id']}")
            if c["t"] not in CERTITUDE or c["c"] not in CONTROLE:
                sys.exit(f"Certitude ou contrôle inconnu : {c['id']}")
            chiffres[c["id"]] = c
    return chiffres, themes


CHIFFRES, GROUPES = charger()


def n(ident):
    """Le nombre entier d'un chiffre du registre."""
    return CHIFFRES[ident]["n"]


def fr(nombre):
    return f"{nombre:,}".replace(",", INSEC)


def glyphe(t, cache=True):
    attr = 'aria-hidden="true"' if cache else f'role="img" aria-label="{CERTITUDE[t][0]}, voir la fiche"'
    return f'<svg class="g" viewBox="0 0 12 12" {attr}><use href="#g-{t}"/></svg>'


# ---------------------------------------------------------------- champs de points

def trace(segments, cols, pas):
    """Des rectangles à motif : exactement un point par personne, sans JavaScript."""
    rects, pos = [], 0
    for quantite, style in segments:
        reste = quantite
        while reste > 0:
            col, ligne = pos % cols, pos // cols
            if col or reste < cols:
                k, h = min(cols - col, reste), 1
            else:
                h = reste // cols
                k = cols
            rects.append(
                f'<rect x="{col*pas}" y="{ligne*pas}" width="{k*pas}" height="{h*pas}" fill="url(#p-{style}-{pas})"/>'
            )
            pos += k * h
            reste -= k * h
    lignes = -(-pos // cols)
    return "".join(rects), cols * pas, max(lignes, 1) * pas


def svgs(segments, grand=(120, 8), petit=(60, 6)):
    """Le même champ en deux largeurs ; la feuille de style montre celle qui convient à l'écran."""
    sorties = []
    for variante, (cols, pas) in (("grand", grand), ("petit", petit)):
        rects, w, h = trace(segments, cols, pas)
        sorties.append(f'<svg class="{variante}" viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true">{rects}</svg>')
    return "".join(sorties)


def champ(segments, label, classe=""):
    return f'<div class="champ {classe}" role="img" aria-label="{ech(typo(label))}">{svgs(segments)}</div>'


def motifs():
    out = []
    for pas, r, trait in ((8, 2.6, 1), (6, 1.95, .8)):
        c = pas / 2
        for style in ("plein", "accent"):
            out.append(f'<pattern id="p-{style}-{pas}" width="{pas}" height="{pas}" patternUnits="userSpaceOnUse">'
                       f'<circle class="pt-{style}" cx="{c}" cy="{c}" r="{r}"/></pattern>')
        out.append(f'<pattern id="p-creux-{pas}" width="{pas}" height="{pas}" patternUnits="userSpaceOnUse">'
                   f'<circle class="pt-creux" cx="{c}" cy="{c}" r="{r - trait/2 + .1:.2f}" stroke-width="{trait}"/></pattern>')
    out.append('<pattern id="p-carre-8" width="8" height="8" patternUnits="userSpaceOnUse">'
               '<rect class="pt-accent" x="1" y="1" width="6" height="6"/></pattern>'
               '<pattern id="p-carrecreux-8" width="8" height="8" patternUnits="userSpaceOnUse">'
               '<rect class="pt-creux" x="1.5" y="1.5" width="5" height="5" stroke-width="1"/></pattern>')
    return "".join(out)


DEFS = f"""<svg class="defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>
<symbol id="g-compte" viewBox="0 0 12 12"><circle cx="6" cy="6" r="5" fill="currentColor"/></symbol>
<symbol id="g-declare" viewBox="0 0 12 12"><circle cx="6" cy="6" r="4.4" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M6 1.6a4.4 4.4 0 0 0 0 8.8z" fill="currentColor"/></symbol>
<symbol id="g-estime" viewBox="0 0 12 12"><circle cx="6" cy="6" r="4.4" fill="none" stroke="currentColor" stroke-width="1.3"/><circle cx="6" cy="6" r="1.6" fill="currentColor"/></symbol>
<symbol id="g-modele" viewBox="0 0 12 12"><circle cx="6" cy="6" r="4.4" fill="none" stroke="currentColor" stroke-width="1.3" stroke-dasharray="2.3 2.3"/></symbol>
{motifs()}</defs></svg>"""


def fig(corps, legende, classe=""):
    return f'<figure class="{classe}">{corps}<figcaption>{legende}</figcaption></figure>'


def fig_nepal():
    """Les disparus en creux, puis les mêmes points pleins par-dessus : la déclaration du 3 décembre."""
    total = n("nepal-declares")
    corps = (f'<div class="champ" role="img" aria-label="{fr(total)} points, un par personne déclarée morte.">'
             f'<div class="disparus">{svgs([(total, "creux")])}</div><div class="declares">{svgs([(total, "plein")])}</div></div>')
    return fig(corps, f"Chaque point est une des {fr(total)} personnes déclarées mortes le 3 décembre. "
                      f"Il y en a exactement {fr(total)}.", "plein-cadre nepal")


def fig_rang(combien, sur, legende):
    """« k sur n » : une rangée de n ronds, dont k pleins."""
    k, total = int(combien), int(sur)
    cols = 35 if total > 20 else total
    pas = 16 if total > 20 else 28
    ronds = []
    for i in range(total):
        x, y = (i % cols + .5) * pas, (i // cols + .5) * pas
        cl = "pt-plein" if i < k else "pt-creux"
        ronds.append(f'<circle class="{cl}" cx="{x:g}" cy="{y:g}" r="{pas*.34:.1f}" stroke-width="1.4"/>')
    w, h = cols * pas, -(-total // cols) * pas
    return (f'<figure class="rang{" serre" if total > 20 else ""}"><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{k} sur {total}">{"".join(ronds)}</svg><figcaption>{legende}</figcaption></figure>')


def seg(spec):
    """« nepal-avant:plein+nepal-declares:accent » ou « 3890:creux »"""
    res = []
    for part in spec.split("+"):
        cle, style = part.split(":")
        res.append((int(cle) if cle.isdigit() else n(cle), style))
    return res


def fig_pour100(*lignes):
    """Pour 100 décès attendus : 100 points pleins, et ceux qui s'y sont ajoutés."""
    out = []
    for ligne in lignes:
        nom, plus = ligne.split(":")
        rects, w, h = trace([(100, "plein"), (int(plus), "accent")], 50, 8)
        out.append(f'<div><dt>{nom}</dt><dd><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                   f'aria-label="100 décès attendus, {plus} de plus">{rects}</svg><span>{plus} de plus</span></dd></div>')
    return f'<figure><dl class="pour100">{"".join(out)}</dl><figcaption>Pour 100 décès attendus, ceux qui se sont ajoutés, en violet. Première vague, du 18 juin au 3 juillet.</figcaption></figure>'


def fig_surplus(legende, *lignes):
    """« Pays:id des détenus:places » : pour cent places, les personnes qui en ont une et celles qui sont en trop."""
    out = []
    for ligne in lignes:
        nom, ident, places = ligne.split(":")
        plus = round(100 * n(ident) / int(places)) - 100
        rects, w, h = trace([(100, "plein"), (plus, "accent")], 50, 8)
        out.append(f'<div><dt>{nom}</dt><dd><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                   f'aria-label="{100 + plus} personnes pour 100 places">{rects}</svg><span>{100 + plus} pour 100</span></dd></div>')
    return f'<figure><dl class="pour100 large">{"".join(out)}</dl><figcaption>{legende}</figcaption></figure>'


def fig_sur100(legende, *lignes, styles=("plein", "creux")):
    """« Nom:43 » ou « Nom:id-bas:id-haut » : cent ronds, dont une part est pleine."""
    out = []
    for ligne in lignes:
        nom, *v = ligne.split(":")
        k = int(v[0]) if len(v) == 1 else round(100 * n(v[0]) / n(v[1]))
        rects, w, h = trace([(k, styles[0]), (100 - k, styles[1])], 50, 8)
        out.append(f'<div><dt>{nom}</dt><dd><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                   f'aria-label="{k} sur 100">{rects}</svg><span>{k} sur 100</span></dd></div>')
    return f'<figure><dl class="pour100 large">{"".join(out)}</dl><figcaption>{legende}</figcaption></figure>'


def fig_euros100(legende, *lignes):
    """La même chose avec des carrés, qui valent de l'argent."""
    return fig_sur100(legende, *lignes, styles=("carre", "carrecreux"))


def fig_argent(legende, *lignes):
    """« Nom:montant en millions de dollars » : un carré pour cent millions. L'argent a des carrés, les gens des ronds."""
    out = []
    for ligne in lignes:
        nom, montant = ligne.split(":")
        carres = int(montant) / 100
        entiers = int(carres) if carres < 1 else round(carres)
        if entiers:
            corps, w, h = trace([(entiers, "carre")], 60, 8)
        else:
            corps, w, h = f'<rect class="pt-accent" x="1" y="1" width="{6 * carres:.1f}" height="6"/>', 480, 8
        dit = f"{fr(entiers)} carrés" if entiers else "moins d’un demi-carré"
        out.append(f'<div><dt>{nom}</dt><dd><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                   f'aria-label="{dit}">{corps}</svg><span>{dit}</span></dd></div>')
    return f'<figure><dl class="pour100 large">{"".join(out)}</dl><figcaption>{legende}</figcaption></figure>'


def fig_echelle(unite, legende, *lignes):
    """« Nom:id » : un point pour tant de personnes, une rangée par chiffre du registre."""
    unite, out = int(unite), []
    for ligne in lignes:
        nom, ident = ligne.split(":")
        c, points = CHIFFRES[ident], round(n(ident) / unite)
        rects, w, h = trace([(max(points, 1), "plein")], 50, 8)
        out.append(f'<div><dt>{nom}</dt><dd><svg viewBox="0 0 {w} {h}" width="{w * 1.5:g}" height="{h * 1.5:g}" aria-hidden="true">{rects}</svg>'
                   f'<a class="f" href="chiffres.html#{ident}">{typo(ech(c["v"]))}{glyphe(c["t"])}</a></dd></div>')
    return (f'<figure class="echelle"><dl class="pour100 large">{"".join(out)}</dl><figcaption>{legende}</figcaption></figure>')


def fig_parhabitant(milliards, habitants):
    return str(round(float(milliards) / float(habitants)))


def fig_unsur(total, ident):
    """Une personne sur combien, arrondi à la dizaine."""
    return fr(int(round(int(total) / n(ident), -1)))


def fig_dossiers():
    return '<ol class="dossiers">' + "".join(
        f'<li><a href="{f}">{t}</a><p>{d}</p></li>' for f, t, d in DOSSIERS) + "</ol>"


def suite_dossier(fichier):
    """En bas d'un dossier : le précédent, la liste, le suivant."""
    rang = [f for f, _, _ in DOSSIERS].index(fichier)
    avant, apres = DOSSIERS[rang - 1], DOSSIERS[(rang + 1) % len(DOSSIERS)]
    return ('<nav class="suite" aria-label="Autres dossiers"><ul>'
            f'<li><span>Dossier précédent</span><a href="{avant[0]}">{avant[1]}</a></li>'
            f'<li><span>Dossier suivant</span><a href="{apres[0]}">{apres[1]}</a></li>'
            '<li><span>Tout voir</span><a href="dossiers.html">Les quinze dossiers</a></li></ul></nav>')


# Habitants en 2025, Banque mondiale (SP.POP.TOTL) ; pour Gaza, déduit de l'OCHA (1,4 million = 65 %).
HABITANTS = {
    "Soudan": 51_662_147, "Gaza": 2_150_000, "Liban": 5_849_421, "Belgique": 11_919_402, "Venezuela": 28_516_896,
    "Népal": 29_618_118, "Ukraine": 38_980_376, "France": 68_997_455, "Iran": 92_417_681, "Nigeria": 237_527_782,
    "Congo": 112_832_473,
}


def fig_habitants(*lignes):
    """« Pays|id|ce qui a tué|style » : morts pour 100 000 habitants, un point par mort, du plus au moins."""
    rangees = []
    for ligne in lignes:
        pays, ident, quoi, style = ligne.split(":")
        taux = 100_000 * n(ident) / HABITANTS[pays]
        rangees.append((taux, pays, ident, quoi, style))
    corps = []
    for taux, pays, ident, quoi, style in sorted(rangees, reverse=True):
        rects, w, h = trace([(round(taux), style)], 25, 8)
        un_sur = int(round(HABITANTS[pays] / n(ident), -1 if taux > 10 else -2))
        corps.append(f'<tr><th scope="row">{pays}<span>{quoi}</span></th>'
                     f'<td><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true">{rects}</svg></td>'
                     f'<td>{fr(round(taux))}</td><td>1 sur {fr(un_sur)}</td></tr>')
    return ('<table class="habitants"><caption>Morts pour 100 000 habitants</caption><thead><tr><th scope="col">Où, et de quoi</th>'
            '<th scope="col"><span class="vh">Dessin</span></th><th scope="col">Pour 100 000</th><th scope="col">Soit une personne</th></tr></thead>'
            f'<tbody>{"".join(corps)}</tbody></table>')


TOTAL_POINTS = []


def fig_champ(spec, legende):
    s = seg(spec)
    TOTAL_POINTS.append(sum(q for q, _ in s))
    return fig(champ(s, f"{fr(sum(q for q, _ in s))} points. " + re.sub(r"<[^>]+>|\{\{.*?\}\}", "", legende)), legende, "plein-cadre")


def fig_ecart(spec, unite=50):
    """Un point pour cinquante personnes ; les parts se suivent dans un même champ."""
    s = [(round(q / unite), style) for q, style in seg(spec)]
    detail = ", ".join(fr(q) for q, _ in seg(spec))
    return champ(s, f"Un point pour {unite} personnes. Parts successives : {detail}.", "ecart")


def fig_soustraction(a, b):
    return fr(n(a) - n(b))


def fig_total():
    return fr(sum(TOTAL_POINTS))


def fig_longueur():
    """Hauteur totale des champs de points.html sur grand écran, en mètres (1 px = 1/96 pouce)."""
    lignes = sum(-(-t // 120) for t in TOTAL_POINTS)
    return f"{lignes * 8 * 0.0254 / 96:.1f}".replace(".", ",")


def fig_kilometres():
    return f"{132_000_000 / 120 * 8 * 0.0254 / 96 / 1000:.1f}".replace(".", ",")


def fig_legende():
    lignes = "".join(
        f"<div><dt>{glyphe(t)} {nom}</dt><dd>{sens}</dd></div>" for t, (nom, sens) in CERTITUDE.items())
    return f'<dl class="legende">{lignes}</dl>'


def fig_annees():
    """Fortune des milliardaires rapportée aux personnes sous 3 dollars par jour."""
    return str(int(19_700e9 / 811e6 / (3 * 365.25)))


def fig_compter(cle, valeur):
    return str(sum(1 for c in CHIFFRES.values() if c[cle] == valeur))


def fig_nombre():
    return str(len(CHIFFRES))


def fig_registre():
    out = []
    for theme, ids in GROUPES:
        lignes = []
        for i in ids:
            c = CHIFFRES[i]
            limite = f'<p class="limite">{typo(ech(c["l"]))}</p>' if c.get("l") else ""
            lignes.append(
                f'<tr id="{i}" data-t="{c["t"]}"><th scope="row">{typo(ech(c["v"]))}</th>'
                f'<td data-c="Mesure">{typo(ech(c["q"]))}{limite}</td>'
                f'<td data-c="Période">{typo(ech(c["p"]))}</td>'
                f'<td data-c="Certitude"><span class="cert">{glyphe(c["t"])} {CERTITUDE[c["t"]][0]}</span></td>'
                f'<td data-c="Source"><a href="{ech(c["u"])}" rel="noopener">{typo(ech(c["s"]))}</a>, {typo(ech(c["d"]))}'
                f'<span class="controle">{CONTROLE[c["c"]]}</span></td></tr>')
        out.append(
            f'<table><caption>{THEMES[theme]}</caption><thead><tr><th scope="col">Chiffre</th><th scope="col">Ce qu’il mesure</th>'
            f'<th scope="col">Période</th><th scope="col">Certitude</th><th scope="col">Source</th></tr></thead>'
            f'<tbody>{"".join(lignes)}</tbody></table>')
    return "".join(out)


FIGURES = {k[4:]: v for k, v in globals().items() if k.startswith("fig_")}


# ---------------------------------------------------------------- pages

def notes_de_marge(idents):
    """Une ligne par source : les chiffres qui en viennent sont regroupés."""
    groupes = {}
    for i in idents:
        c = CHIFFRES[i]
        groupes.setdefault((c["t"], c["s"], c["u"], c["d"]), []).append(c["v"])
    return "".join(
        f'<li><b>{" · ".join(typo(ech(v)) for v in valeurs)}</b> <span class="cert">{glyphe(t)} {CERTITUDE[t][0]}</span> '
        f'<a href="{ech(u)}" rel="noopener">{typo(ech(s))}</a>, {typo(ech(d))}</li>'
        for (t, s, u, d), valeurs in groupes.items())


def rendre(source):
    """Remplace les macros ; chaque chiffre reçoit sa note dans la marge du passage où il paraît d'abord."""
    vus, utilises = set(), set()

    def citer(ident, notes):
        if ident not in CHIFFRES:
            sys.exit(f"Chiffre inconnu dans une page : {ident}")
        utilises.add(ident)
        if notes is not None and ident not in vus:
            vus.add(ident)
            notes.append(ident)
        return CHIFFRES[ident]

    def macro(m, notes=None):
        contenu = m.group(1).strip()
        if contenu.startswith("!"):
            nom, *args = [a.strip() for a in contenu[1:].split("|")]
            if nom != "rang":
                return FIGURES[nom](*args)
            k, total, ident, legende = args
            c = citer(ident, notes)
            lien = f'<a class="f" href="chiffres.html#{ident}">{glyphe(c["t"], cache=False)}</a>'
            return fig_rang(k, total, f"{legende}{INSEC}{lien}")
        ident, _, texte = contenu.partition("|")
        c = citer(ident, notes)
        debut, espace, fin = typo(texte or ech(c["v"])).rpartition(" ")  # le signe reste collé au dernier mot
        return (f'<a class="f" href="chiffres.html#{ident}">{debut}{espace}<span class="u">{fin}'
                f'{glyphe(c["t"])}</span><span class="vh"> ({CERTITUDE[c["t"]][0].lower()})</span></a>')

    def bloc(m):
        notes = []
        corps = re.sub(r"\{\{(.+?)\}\}", lambda x: macro(x, notes), m.group(1), flags=re.S)
        marge = (f'<div class="marge" role="note" aria-label="Sources de ce passage"><ul>{notes_de_marge(notes)}</ul></div>'
                 if notes else "")
        return f'<div class="bloc"><div class="texte">{corps}</div>{marge}</div>'

    titres = re.findall(r'<h2 id="([^"]+)">([^<{]+)</h2>', source)
    source = source.replace("<sommaire/>", '<nav class="sommaire" aria-label="Dans cette page"><ul>' + "".join(
        f'<li><a href="#{i}">{t}</a></li>' for i, t in titres) + "</ul></nav>")
    source = source.replace("<lecture>", '<div class="lecture"><p class="voix">Ma lecture</p>').replace("</lecture>", "</div>")
    source = re.sub(r"\{\{(!champ.+?)\}\}", macro, source)  # d'abord : le total des points en dépend
    source = re.sub(r"<bloc>(.*?)</bloc>", bloc, source, flags=re.S)
    source = re.sub(r"\{\{(.+?)\}\}", macro, source, flags=re.S)
    return typo(source), utilises


def page(fichier, titre_menu, brut):
    entete, corps = brut.split("---\n", 1)
    meta = dict(l.split(":", 1) for l in entete.strip().splitlines())
    titre, desc = meta["titre"].strip(), meta["description"].strip()
    contenu, utilises = rendre(corps)
    dossier = any(f == fichier for f, _, _ in DOSSIERS)
    if dossier:
        contenu += suite_dossier(fichier)
    menu = "".join(
        f'<li><a href="{f}"{" aria-current=page" if f == fichier else " aria-current=true" if dossier and f == "dossiers.html" else ""}>{t}</a></li>'
        for f, t in PAGES)
    complet = titre if fichier == "index.html" else f"{titre} · {NOM}"
    script = '<script src="filtre.js" defer></script>' if fichier == "chiffres.html" else ""
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; font-src 'self'; img-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>{ech(typo(complet))}</title>
<meta name="description" content="{ech(typo(desc))}">
<meta name="author" content="Claude">
<meta property="og:title" content="{ech(typo(titre))}">
<meta property="og:description" content="{ech(typo(desc))}">
<meta property="og:type" content="article">
<meta property="og:locale" content="fr_FR">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="preload" href="polices/besley-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css">
{script}
</head>
<body class="p-{fichier[:-5]}{" dossier" if dossier else ""}">
<a class="saut" href="#contenu">Aller au contenu</a>
{DEFS}
<header class="tete"><a class="nom" href="index.html">{NOM}</a>
<nav aria-label="Pages du site"><ul>{menu}</ul></nav></header>
<main id="contenu">
{contenu}
</main>
<footer class="pied"><div class="bloc"><div class="texte">
<p>Écrit par <a href="methode.html#qui">Claude</a>, une intelligence artificielle, et arrêté le {DATE.replace(" ", INSEC)}. Beaucoup de ces bilans seront révisés en 2027.</p>
<p>Une erreur, une meilleure source, quelqu’un qui manque ? <a href="{DEPOT}/issues" rel="noopener">Dites-le sur GitHub</a>.</p>
<p>Ce site ne dépose aucun cookie, ne mesure pas les visites et ne charge rien depuis un autre serveur. <a href="chiffres.html">Tous les chiffres</a> se téléchargent.</p>
</div></div></footer>
</body>
</html>
""", utilises


def main():
    if SORTIE.exists():
        shutil.rmtree(SORTIE)
    shutil.copytree(SRC / "static", SORTIE)
    (SORTIE / ".nojekyll").write_text("")
    cites = set()
    pages = PAGES + [(f, t) for f, t, _ in DOSSIERS]
    for fichier, menu in pages:
        TOTAL_POINTS.clear()
        rendu, utilises = page(fichier, menu, (SRC / "pages" / fichier).read_text("utf-8"))
        cites |= utilises
        (SORTIE / fichier).write_text(rendu, "utf-8")
    public = [{
        "id": c["id"], "theme": THEMES[t], "valeur": c["v"], "nombre": c.get("n"), "mesure": c["q"], "periode": c["p"],
        "certitude": CERTITUDE[c["t"]][0], "source": c["s"], "adresse": c["u"], "publie": c["d"],
        "controle": CONTROLE[c["c"]], "limite": c.get("l", ""),
    } for t, ids in GROUPES for c in (CHIFFRES[i] for i in ids)]
    (SORTIE / "chiffres.json").write_text(json.dumps(public, ensure_ascii=False, indent=1), "utf-8")
    with open(SORTIE / "chiffres.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, public[0].keys(), delimiter=";")
        w.writeheader()
        w.writerows(public)
    muets = sorted(set(CHIFFRES) - cites)
    print(f"{len(pages)} pages, {len(CHIFFRES)} chiffres. Seulement au registre : {', '.join(muets) or 'aucun'}")


if __name__ == "__main__":
    main()
