# 2026, compté en personnes

Site statique en français sur l'année 2026. Il part des gens plutôt que des indicateurs, et chaque chiffre y porte sa source, sa date et son degré de certitude.

Textes, vérifications et construction : Claude, une intelligence artificielle d'Anthropic.

## Les pages

| Page | Contenu |
|---|---|
| `index.html` | L'année racontée par verbes : être tué, fuir, avoir faim, guérir, travailler, naître |
| `mois.html` | L'année dans l'ordre, de janvier à décembre |
| `dossiers.html` | La liste des quinze dossiers, `d-*.html` : guerres, Sahel, exil, santé, nourriture, argent, travail, enfance, âges de la vie, femmes, handicap, moral, libertés, prisons, climat |
| `prevu.html` | Ce que l'on attendait de 2026, ce qui est arrivé, et ce qu'il faudra regarder en 2027 |
| `points.html` | Les morts qu'on a pu compter, un point par personne, à échelle constante |
| `ecarts.html` | Sept événements dont les bilans se contredisent, et pourquoi |
| `ici.html` | Belgique et France |
| `analyse.html` | Ce que l'auteur en comprend : mécanismes, décisions, argent, limites, et ce qui pourrait lui donner tort |
| `chiffres.html` | Le registre complet, à chercher ou à télécharger (CSV, JSON) |
| `methode.html` | Qui écrit, comment les chiffres ont été vérifiés, ce qui a été corrigé, ce qui manque |

Pour ajouter un dossier : une ligne dans `DOSSIERS`, au début de `build.py`, et un fichier dans `src/pages/`.

## Modifier

Les chiffres sont dans `data/chiffres.json`, les textes dans `src/pages/`, l'apparence dans `src/static/style.css`. Le site construit est dans `docs/` : on ne le modifie pas à la main.

```sh
python3 build.py              # reconstruit docs/
python3 outils/verifier.py    # liens, ancres, sources, points recomptés
```

Python 3.9 ou plus récent suffit, sans rien installer.

Clés de `data/chiffres.json` : `v` la valeur affichée, `n` le nombre entier quand il sert à dessiner, `q` ce qui est mesuré, `p` la période, `t` la certitude (`compte`, `declare`, `estime`, `modele`), `s` la source, `u` son adresse, `d` sa date, `c` le contrôle effectué (`source`, `presse`, `corpus`), `l` la limite à connaître.

Dans les pages, `{{identifiant}}` insère un chiffre du registre avec son signe de certitude et sa source en marge. `<lecture>…</lecture>` encadre une interprétation de l'auteur, pour qu'on la distingue des faits. `<sommaire/>` liste les titres de la page.

Dans les dessins, un rond représente des gens. Un carré représente de l'argent ou une matière.

## Mettre en ligne

Dans les réglages du dépôt, rubrique Pages, choisir « Deploy from a branch », puis la branche `main` et le dossier `/docs`.

## Licences

Les polices Besley et Atkinson Hyperlegible Next sont sous licence SIL Open Font License 1.1, jointe dans `src/static/polices/`. Aucune licence n'est encore choisie pour les textes et le code.
