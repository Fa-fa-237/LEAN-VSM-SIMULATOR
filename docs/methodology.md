# Méthodologie — Lean VSM Simulator

## Value Stream Mapping (VSM)

### Principe
La VSM cartographie tous les flux (matière et information) nécessaires pour transformer une matière première en produit livré au client. Elle distingue les activités à **valeur ajoutée (VA)** des activités **sans valeur ajoutée (NVA)**.

### Calculs implémentés

**Lead time total par ordre :**
```
LT = Σ(cycle_time + setup_time + wait_time + transport_time + rework_time)
```

**VA Ratio :**
```
VA Ratio = Σ(cycle_time des étapes VA) / LT total
```
Benchmark industrie : 15–30%. World class > 30%.

**Détection du goulet (Theory of Constraints) :**
```
Bottleneck Score = 0.4 × (utilisation / max_utilisation)
                 + 0.35 × (1/OEE / max_stress)
                 + 0.25 × (wait_aval / max_wait)
```

---

## TIMWOOD — Les 7 gaspillages

| Code | Gaspillage | Définition | Indicateurs dans les données |
|---|---|---|---|
| T | Transport | Déplacements inutiles de matière | `transport_time_min` |
| I | Inventory | Stocks et encours excessifs | `qty_wip`, `days_cover` |
| M | Motion | Déplacements inutiles d'opérateurs | Observations terrain |
| W | Waiting | Attentes entre opérations | `wait_time_min` |
| O1 | Overproduction | Produire plus/avant la demande | `qty_produced / qty_ordered > 1` |
| O2 | Over-processing | Opérations sans valeur | Observations terrain |
| D | Defects | Rebuts, retouches, non-conformités | `rework_time_min`, `quality_events` |

### Formule de scoring
```
Priority Score = Fréquence (1–5) × Impact (1–5) / Effort (1–5)

Score ≥ 5.0  →  Quick Win  (action immédiate, ROI rapide)
Score ≥ 2.5  →  30 jours   (chantier court terme)
Score < 2.5  →  90 jours   (projet moyen terme)
```

---

## État cible — Hypothèses de gains

Les gains de l'état cible sont estimés sur la base de benchmarks sectoriels :

| Levier | Hypothèse par défaut | Source |
|---|---|---|
| Réduction attente | -40% | SMED + lissage de charge |
| Réduction transport | -30% | Réimplantation en flux |
| Réduction retouche | -50% | Poka-Yoke + autocontrôle |
| Gain OEE goulet | +12 pts | TPM ciblée |
| Réduction setup | -25% | SMED phase 1 |

Ces paramètres sont ajustables via les sliders de la page État cible.

---

## Datasets synthétiques

Les données ont été générées avec des distributions statistiques calées sur des données industrielles réelles anonymisées :

- **Temps de cycle** : loi log-normale (reflète la variabilité terrain)
- **Temps d'attente** : log-normale avec multiplicateur × 1.8 devant le goulet
- **WIP** : saisonnalité sinusoïdale sur 12 mois
- **Taux de défauts** : cohérents avec les référentiels sectoriels (chimique 4%, agro 5.5%)
- **TIMWOOD** : scores dominants par secteur (W en chimique, O1 en FMCG, D+I en agro)

Graine de reproductibilité : `SEED = 42` dans `generate_datasets.py`.
