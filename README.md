# Intraoperative driving pressure → in-hospital mortality after noncardiac surgery — analysis code

Analysis code for a two-cohort retrospective study examining the association between
**intraoperative driving pressure** and **in-hospital mortality** after noncardiac surgery
under general anesthesia.

- **Primary exposure:** dynamic driving pressure, ΔP_dyn = peak inspiratory pressure (PIP) − PEEP,
  summarized per case as the median of time-matched PIP − PEEP values.
- **Refinement (derivation cohort only):** static driving pressure, ΔP_stat = plateau pressure
  (Pplat) − PEEP.
- **Secondary exposure:** mechanical power (simplified Gattinoni formula).
- **Primary outcome:** in-hospital mortality.
- **Design:** derivation cohort (INSPIRE) + external-validation cohort (MOVER); reported according
  to STROBE. The study is positioned as prognostic/risk-stratification, not causal.

- **Derivation cohort:** INSPIRE (Seoul National University Hospital), via PhysioNet
  (https://physionet.org/content/inspire/, credentialed access).
- **External-validation cohort:** MOVER (University of California, Irvine), Epic-era subset,
  accessed under a UC Irvine data-use agreement (https://mover.ics.uci.edu/).

This repository is released in accordance with the MOVER data-use agreement, which requires
that analysis code supporting any publication be made openly available.

## What this repository does and does not contain

- **Contains:** the exposure-extraction, cohort-assembly, modelling, table and figure scripts for
  both cohorts, plus aggregate result summaries (`results/`, no individual records).
- **Does NOT contain:** any patient-level data, derived case-level tables, credentials, or the
  data-download utilities. Neither INSPIRE nor MOVER may be redistributed. Obtain the data
  directly from the sources above.

All analyses are designed to run **locally** on case-level de-identified data. Per the PhysioNet
responsible-use guidance, patient-level records must not be sent to any cloud/LLM service; the
scripts here perform only local computation.

## Pipeline

### INSPIRE (derivation) — `inspire/`

| step | script | output |
|------|--------|--------|
| 1 | `d01-driving-pressure.py` | per-case dynamic ΔP (PIP − PEEP, time-matched), static ΔP (Pplat − PEEP), mechanical power and covariates from `operations.csv.gz` + `vitals.csv.gz` |
| 1b | `d01b-ward-mediators.py` | postoperative ward events (mechanical ventilation / CRRT / ECMO) from `ward_vitals.csv.gz` (mediator) |
| 1c | `d01c-ebl-rbc.py` | per-case estimated blood loss and RBC transfusion, read from the item-row stream on stdin (`op,...,item,value`, items `ebl`/`rbc`) |
| 2 | `d02-merge.py` | analytic cohort + STROBE cascade: merges ΔP exposure, intraoperative-hypotension burden (AUT₆₅), surgical magnitude and the mediator. **Reads the AUT₆₅ exposure (`01-IOH-burden-perop.csv`) produced by the companion pipeline (repository `inflammation-ioh-aki`, step 01)** |
| 3 | `d03-main-analysis.py` | main models M1–M5 (multivariable logistic regression, patient-level cluster-robust SE), quartile dose–response, static ΔP, mechanical power, mediation (postoperative mechanical ventilation), E-value |
| 5 | `d05-table1-inspire.py` | Table 1 (INSPIRE, by survival status) |
| 7 | `d07-figures.py` | Figures 1–3 (STROBE flow, forest plot, dose–response). Values are taken from the step outputs above; requires matplotlib |

### MOVER (external validation) — `mover/`

| step | script | notes |
|------|--------|-------|
| — | `parse_vent.py` | stream-extract intraoperative PEEP / PIP / tidal-volume rows from the flowsheet archive (read stdin → write `intraop_vent_file1.csv`); streaming avoids decompressing the full multi-hundred-GB archive |
| 4 | `d04-mover-validation.py` | cohort assembly, M3-equivalent model, quartiles, PIP-adjusted stress test. Expects `intraop_vent_file1.csv` (output of `parse_vent.py`), the MOVER `patient_information.csv`, and the MOVER hypotension burden (`m01-IOH-burden.csv`, produced by the companion repository `inflammation-ioh-aki`) |
| 6 | `d06-table1-mover.py` | Table 1 (MOVER, by survival status) |

### Aggregate results — `results/`

Summary text files produced by the steps above (counts, model estimates, Table 1 values). No
individual-level records.

## Paths & data layout

Scripts resolve inputs/outputs relative to their own location and expect the downloaded data
beside the code; several scripts point to the sibling data folder used on the original machine
(`../../第十一篇-数据/...`). Adjust the path constants at the top of `d01-driving-pressure.py`,
`d01b-ward-mediators.py`, `d02-merge.py`, `d04-mover-validation.py` and the `OUT` line of
`d07-figures.py` to your own layout before running. The analysis steps were executed on Windows
with Python 3.11+.

## Environment

Python ≥ 3.11. See `requirements.txt`. No GPU or network needed at analysis time.

## Reproducing

1. Obtain INSPIRE and MOVER through their respective agreements (links above).
2. Place each dataset beside the code as described in the script headers.
3. Run the steps in order within each cohort folder (`d01 → d01b/d01c → d02 → d03`, then the
   tables and figures; MOVER: `parse_vent.py` → `d04` → `d06`).
4. The hypotension-burden exposure (AUT₆₅) is derived by the companion repository
   `inflammation-ioh-aki` (https://github.com/injuly-hub/inflammation-ioh-aki).

## Citation

If you use this code, please cite the associated article (citation to be added on acceptance).
