# Data Dictionary — Lean VSM Simulator

Description complète des 7 tables et de leurs colonnes.

---

## workstations

| Colonne | Type | Description |
|---|---|---|
| workstation_id | VARCHAR PK | Identifiant unique du poste |
| plant_id | VARCHAR | Identifiant usine |
| name | VARCHAR | Nom du poste de travail |
| sector | VARCHAR | Secteur industriel |
| capacity_shifts | INT | Nombre de shifts (1–3) |
| available_time_min | FLOAT | Temps disponible par jour (minutes) |
| oee_rate | FLOAT | OEE actuel (0–1) |
| takt_time_target_min | FLOAT | Takt time cible (minutes) |
| nb_operators | INT | Nombre d'opérateurs affectés |
| machine_age_years | INT | Âge de l'équipement (années) |
| maintenance_score | INT | Score maintenance (1 = mauvais, 10 = excellent) |
| bottleneck_flag | BOOLEAN | True si poste identifié comme goulet |

---

## production_orders

| Colonne | Type | Description |
|---|---|---|
| order_id | VARCHAR PK | Identifiant unique de l'ordre |
| plant_id | VARCHAR | Identifiant usine |
| sector | VARCHAR | Secteur industriel |
| product_family | VARCHAR | Famille de produit |
| sku | VARCHAR FK | Référence produit |
| qty_ordered | INT | Quantité commandée |
| qty_produced | INT | Quantité réellement produite |
| order_date | DATE | Date de lancement |
| due_date | DATE | Date de livraison prévue |
| priority_level | INT | Niveau de priorité (1 = faible, 5 = critique) |
| customer_segment | VARCHAR | Segment client |

---

## process_steps

Table centrale — une ligne = un passage d'un ordre sur un poste.

| Colonne | Type | Description |
|---|---|---|
| step_id | VARCHAR PK | Identifiant unique de l'étape |
| order_id | VARCHAR FK | Référence ordre de fabrication |
| workstation_id | VARCHAR FK | Référence poste |
| step_name | VARCHAR | Nom de l'étape |
| step_sequence | INT | Position dans le flux (1 = premier) |
| cycle_time_min | FLOAT | **Temps à valeur ajoutée** (minutes) |
| setup_time_min | FLOAT | Temps de réglage/changement série (minutes) |
| wait_time_min | FLOAT | **NVA — Attente** avant traitement (minutes) |
| transport_time_min | FLOAT | **NVA — Transport** entre postes (minutes) |
| rework_time_min | FLOAT | **NVA — Retouche** (0 si pas de défaut) |
| is_va | BOOLEAN | True si l'étape est à valeur ajoutée |
| planned_start | TIMESTAMP | Début planifié |
| actual_start | TIMESTAMP | Début réel |

**Note VSM** : `lead_time_ordre = SUM(cycle + setup + wait + transport + rework)` par order_id.

---

## quality_events

| Colonne | Type | Description |
|---|---|---|
| event_id | VARCHAR PK | Identifiant événement qualité |
| step_id | VARCHAR FK | Étape concernée |
| order_id | VARCHAR FK | Ordre concerné |
| event_type | ENUM | `defect` / `rework` / `scrap` |
| defect_category | VARCHAR | Catégorie de défaut (spécifique secteur) |
| qty_affected | INT | Quantité concernée |
| cost_impact_eur | FLOAT | Coût estimé (€) |
| detection_stage | VARCHAR | Stade de détection |
| root_cause_code | VARCHAR | Cause racine identifiée |
| corrective_action | VARCHAR | Action corrective appliquée |
| event_date | DATE | Date de l'événement |

---

## inventory_levels

Snapshot hebdomadaire des stocks par poste.

| Colonne | Type | Description |
|---|---|---|
| inventory_id | VARCHAR PK | Identifiant snapshot |
| workstation_id | VARCHAR FK | Poste concerné |
| sku | VARCHAR FK | Référence produit |
| snapshot_date | DATE | Date du relevé |
| qty_wip | INT | Encours (Work In Progress) |
| qty_finished | INT | Stock produit fini en attente |
| days_cover | FLOAT | Couverture en jours |
| reorder_point | INT | Point de réapprovisionnement |
| obsolescence_pct | FLOAT | Taux d'obsolescence (%) |
| storage_cost_eur | FLOAT | Coût de stockage journalier (€) |

---

## timwood_observations

Une ligne = une observation terrain d'un gaspillage.

| Colonne | Type | Description |
|---|---|---|
| obs_id | VARCHAR PK | Identifiant observation |
| workstation_id | VARCHAR FK | Poste observé |
| order_id | VARCHAR FK | Ordre en cours lors de l'observation |
| obs_date | DATE | Date d'observation |
| waste_type | ENUM | `T` / `I` / `M` / `W` / `O1` / `O2` / `D` |
| waste_label | VARCHAR | Libellé (Transport, Inventory, etc.) |
| frequency_score | INT | Fréquence d'apparition (1 = rare, 5 = systématique) |
| impact_score | INT | Impact sur le flux (1 = mineur, 5 = bloquant) |
| effort_score | INT | Effort de correction (1 = facile, 5 = complexe) |
| priority_score | FLOAT | **F × I / E** — score de priorisation |
| description | TEXT | Description textuelle de l'observation |
| observer_role | VARCHAR | Rôle de l'observateur |
| action_id | VARCHAR FK | Action associée dans action_plan |

**Types TIMWOOD** :
- T = Transport (déplacements inutiles de matière)
- I = Inventory (stocks excessifs)
- M = Motion (déplacements inutiles d'opérateurs)
- W = Waiting (attentes)
- O1 = Overproduction (produire trop ou trop tôt)
- O2 = Over-processing (opérations sans valeur ajoutée)
- D = Defects (rebuts, retouches)

---

## action_plan

| Colonne | Type | Description |
|---|---|---|
| action_id | VARCHAR PK | Identifiant action |
| obs_id | VARCHAR FK | Observation source |
| workstation_id | VARCHAR FK | Poste concerné |
| label | VARCHAR | Libellé de l'action |
| waste_type | ENUM | Type de gaspillage adressé |
| priority_score | FLOAT | Score hérité de l'observation |
| gain_time_min | FLOAT | Gain temps estimé (minutes/cycle) |
| gain_cost_eur | FLOAT | Gain coût estimé (€/période) |
| effort_days | INT | Effort de mise en œuvre (jours) |
| horizon | ENUM | `quick_win` / `30j` / `90j` |
| status | ENUM | `open` / `in_progress` / `closed` |
