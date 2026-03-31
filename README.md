# Lean VSM Simulator

**Diagnostic Lean automatisé en moins d'1h — sans expertise préalable.**

Reproduction open source de la démarche terrain Air Liquide : VSM état actuel → état cible, détection des 7 gaspillages TIMWOOD, plan d'action priorisé, export PDF.

[![Tests](https://github.com/VOTRE_USERNAME/lean-vsm-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/VOTRE_USERNAME/lean-vsm-simulator/actions)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Demo](https://img.shields.io/badge/demo-streamlit-red.svg)](https://VOTRE_APP.streamlit.app)

---

## Contexte métier

Une VSM (Value Stream Mapping) manuelle mobilise 2 à 3 jours d'expert et produit un livrable non reproductible. Ce simulateur automatise le diagnostic à partir de données de production existantes (exports ERP/MES) et génère en quelques minutes :

- Le **lead time total** et le ratio VA/NVA par poste
- La **cartographie VSM** état actuel avec identification des goulets
- Le **scoring TIMWOOD** (Fréquence × Impact / Effort) pour prioriser les actions
- L'**état cible** avec estimation des gains temps et coûts
- Un **rapport PDF** exportable

---

## Démo rapide

```bash
git clone https://github.com/VOTRE_USERNAME/lean-vsm-simulator.git
cd lean-vsm-simulator
pip install -r requirements.txt
streamlit run app.py
```

L'app se lance sur `http://localhost:8501` avec les datasets synthétiques inclus.

---

## Structure du projet

```
lean-vsm-simulator/
├── app.py                        # Point d'entrée Streamlit
├── config.py                     # Constantes globales
├── requirements.txt
├── pages/
│   ├── 01_vsm_etat_actuel.py     # VSM + lead time + goulets
│   ├── 02_gaspillages_timwood.py # Scoring 7 gaspillages
│   ├── 03_etat_cible.py          # VSM cible + gains potentiels
│   └── 04_plan_action.py         # Plan priorisé + export PDF
├── modules/
│   ├── data_loader.py            # Lecture CSV / upload fichier
│   ├── vsm_engine.py             # Calculs lead time, VA ratio
│   ├── timwood_scorer.py         # Scoring F×I/E + ranking
│   ├── bottleneck.py             # Détection goulets d'étranglement
│   ├── vsm_target.py             # État cible + estimation gains
│   └── report_pdf.py             # Export PDF automatique
├── data/
│   ├── chimique/                 # 7 CSV — 820 ordres, 18 mois
│   ├── fmcg/                     # 7 CSV — 2100 ordres, 12 mois
│   └── agroalimentaire/          # 7 CSV — 1250 ordres, 12 mois
├── tests/
│   ├── test_vsm_engine.py
│   ├── test_timwood_scorer.py
│   └── test_data_loader.py
├── notebooks/
│   ├── 01_eda_chimique.ipynb
│   ├── 02_eda_fmcg.ipynb
│   └── 03_vsm_walkthrough.ipynb
└── docs/
    ├── methodology.md
    └── data_dictionary.md
```

---

## Les 3 datasets synthétiques

Générés à partir de distributions industrielles réelles (lognormale pour les temps de cycle, saisonnalité WIP, taux de rebut sectoriels) :

| Secteur | Ordres | Postes | Durée | Gaspillage dominant |
|---|---|---|---|---|
| Chimique | 820 | 6 | 18 mois | Waiting (setups longs) |
| FMCG | 2 100 | 10 | 12 mois | Overproduction |
| Agroalimentaire | 1 250 | 8 | 12 mois | Defects + Inventory (DLC) |

Pour régénérer les données : `python data/generate_datasets.py`

---

## Méthodologie

### VSM (Value Stream Mapping)
- **Lead time total** = somme cycle + attente + transport + setup par ordre
- **VA ratio** = temps à valeur ajoutée / lead time total
- **Goulet** = poste avec OEE × disponibilité la plus contrainte

### Scoring TIMWOOD
```
Priority Score = Fréquence (1–5) × Impact (1–5) / Effort (1–5)
```
Score ≥ 5 → Quick Win | Score ≥ 2.5 → 30 jours | Score < 2.5 → 90 jours

### État cible
Gains estimés par réduction des NVA identifiées, modélisés sur les benchmarks sectoriels (réduction 30–50% des temps d'attente, +15 pts OEE sur goulet).

---

## Stack technique

- **Python 3.11** — pandas, numpy, matplotlib
- **Streamlit** — interface interactive multi-pages
- **ReportLab** — export PDF
- **pytest** — tests unitaires
- **GitHub Actions** — CI/CD

---

## Utiliser vos propres données

L'app accepte l'upload de vos fichiers CSV en respectant le format des datasets fournis. Le dictionnaire de données complet est disponible dans [`docs/data_dictionary.md`](docs/data_dictionary.md).

---

## Licence

MIT — libre d'utilisation, de modification et de distribution.
