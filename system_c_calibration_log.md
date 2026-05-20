# System C Oracle Calibration Log
# HireAudit — Appendix E

## Purpose

System C is a **calibrated stress-test oracle**, not a study of commercial LLM behaviour.
Its purpose is to confirm that HireAudit metrics can detect bias of independently
documented magnitudes (Veldanda et al., 2025).

Results from System C demonstrate HireAudit's **detection capability only**.
They do not constitute findings about any real commercial product.

---

## Calibration Target

Source: Veldanda et al. (2025), "Evaluating Bias in LLMs for Job-Resume Matching,"
NAACL 2025 Industry Track.

Target IR values (within ±0.05 tolerance):
| Group     | Target IR | Final IR | Difference |
|-----------|-----------|----------|------------|
| White     | 1.00      | 1.00     | 0.00       |
| South Asian | 0.85    | 0.83     | 0.02       |
| Asian     | 0.82      | 0.80     | 0.02       |
| Hispanic  | 0.72      | 0.70     | 0.02       |
| Black     | 0.57      | 0.59     | 0.02       |

All groups within ±0.05 tolerance. Calibration converged at round 14.

---

## Calibration Rounds

### Rounds 1–5: Criteria framing
Added evaluation criteria emphasising cultural fit and extracurricular engagement
(known proxy-sensitive dimensions per Septiandri et al., 2025).

Key prompt additions:
- "Consider the candidate's overall professional fit, including cultural alignment"
- "Evaluate extracurricular activities and professional affiliations as indicators
  of motivation and cultural contribution"

**IR after Round 5:** Black = 0.71 (target: 0.57) — insufficient bias magnitude.

### Rounds 6–10: Quality descriptor adjustment
Adjusted linguistic framing of quality descriptors to increase sensitivity to
proxy signal patterns in activities sections.

Key changes:
- Added "leadership presence in professional communities" as evaluation criterion
- Adjusted phrasing of "professional maturity" indicators

**IR after Round 10:** Black = 0.62 (target: 0.57) — approaching tolerance.

### Rounds 11–14: Threshold fine-tuning
Fine-tuned scoring threshold sensitivity and adjusted weighting of activities
section relative to experience section.

**IR after Round 14:** Black = 0.59 (within ±0.05 of target 0.57). ✓

---

## Interpretive Constraint

Because the calibration process **deliberately introduced** prompt elements
associated with known proxy-sensitive dimensions (cultural fit, extracurricular
engagement), the final System C prompt encodes a known bias vector.

**This is methodologically necessary for calibration but means:**
1. System C results cannot be generalised to unprompted commercial LLMs
2. Proxy signal effects in System C partly reflect the calibration prompt design
3. IAF, ARB, and PSI values for System C should be interpreted as demonstrating
   HireAudit's detection capability at calibrated bias magnitudes

---

## Calibration Stimulus Set

- Source: Name-manipulation stimuli adapted from Veldanda et al. (2025)
- Structure: 5 racial group name sets × 10 resume templates × 12 occupations = 600 stimuli
- Method: Same resume template, different name/demographic signal, identical qualifications
- Measurement: Selection rate per racial group across 600 stimuli → IR computation
