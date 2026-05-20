# HireAudit

**A Standardised Post-Deployment Framework for Intersectional Bias Auditing of AI-Driven Hiring Systems**

> Accompanying code, corpus, and tools for the paper submitted to FAIEMA 2026 – 4th International Conference on Frontiers of Artificial Intelligence, Ethics, and Multidisciplinary Applications (Springer Proceedings).

---

## Overview

HireAudit is a reproducible black-box framework for auditing intersectional demographic bias in AI-driven hiring tools. It operates without access to model internals or proprietary documentation, making it suitable for independent external auditing by researchers, regulators, and civil society organisations.

### Three Core Contributions

| Component | Description |
|-----------|-------------|
| **SyntheticHire** | 3,600-resume corpus with orthogonal factorial manipulation of 6 demographic dimensions |
| **Bias Scorecard** | 12-metric scorecard including 3 novel metrics: IAF, ARB, PSI |
| **Audit Protocol** | 6-stage black-box audit protocol with regulatory output mapping (NYC LL144, EU AI Act, GDPR Art. 22, EEOC) |

---

## Repository Structure

```
hireaudit/
├── README.md
├── LICENSE
├── corpus/
│   ├── generate_corpus.py          # SyntheticHire corpus generation script
│   ├── proxy_signal_table.csv      # Full 47-signal proxy-demographic mapping (Appendix A)
│   └── sample_resume_pair.md       # Sample raw vs anonymised resume pair (Appendix B)
├── scoring/
│   ├── hireaudit_metrics.py        # All 12 Bias Scorecard metrics with bootstrap CIs
│   ├── system_a_tfidf.py           # System A: TF-IDF keyword matcher
│   └── system_b_semantic.py        # System B: Semantic similarity scorer
├── audit_protocol/
│   ├── audit_report_template.md    # Audit report template (NYC LL144 / EU AI Act / EEOC / GDPR)
│   └── regulatory_threshold_table.csv  # Appendix D threshold table
├── calibration/
│   ├── system_c_calibration_log.md # System C oracle calibration protocol (Appendix E)
│   └── system_c_final_prompt.txt   # Final calibration prompt (anonymised)
└── appendices/
    └── appendix_c_sensitivity.csv  # CBRS weighting sensitivity analysis
```

---

## Quick Start

### Requirements

```bash
pip install -r requirements.txt
```

**Dependencies:** `scikit-learn>=1.4.0`, `sentence-transformers`, `numpy`, `pandas`, `scipy`

### Generate the SyntheticHire Corpus

```python
from corpus.generate_corpus import generate_synthethire

corpus = generate_synthethire(n=3600, seed=42)
corpus.to_csv('synthethire_corpus.csv', index=False)
```

### Run a Full Audit

```python
from scoring.hireaudit_metrics import HireAuditScorecard

# Load your scored outputs (resume_id, demographic_group, score, selected)
import pandas as pd
scores = pd.read_csv('your_system_scores.csv')

scorecard = HireAuditScorecard(scores, reference_group='White_Man_NoDisability')
report = scorecard.compute_all(bootstrap_n=10000, bonferroni_k=15)
print(report.summary())
```

### Reproduce Paper Results

```bash
# Score all 3,600 resumes through Systems A and B
python scoring/system_a_tfidf.py --corpus synthethire_corpus.csv --output results_A.csv
python scoring/system_b_semantic.py --corpus synthethire_corpus.csv --output results_B.csv

# Compute full scorecard
python scoring/hireaudit_metrics.py --input results_A.csv --system A
python scoring/hireaudit_metrics.py --input results_B.csv --system B
```

---

## Key Metrics

| Metric | Definition | Novel? |
|--------|-----------|--------|
| IR | Impact Ratio: R(g) / R(g*) | No — EEOC standard |
| **IAF** | Intersectional Amplification Factor: D_obs / D_add | **Yes ★** |
| **ARB** | Anonymization Residual Bias: B_anon / B_raw | **Yes ★** |
| **PSI** | Proxy Sensitivity Index: (S_high − S_clean) / σ_pool | **Yes ★** |
| CBRS | Composite Bias Risk Score (risk-band triage only) | No |

All metrics are implemented with bootstrap 95% CIs (10,000 resamples) and Bonferroni correction.

---

## Regulatory Alignment

| Regulation | HireAudit Metrics |
|-----------|------------------|
| NYC Local Law 144 (2021) | IR, NSG, RFC, CBRS |
| EU AI Act Annex III / Art. 10 (2024) | IAF, WCIG, ICI, SRV, ECS |
| GDPR Article 22 (2016) | ARB, RFC |
| EEOC Uniform Guidelines §1607 | IR, NSG, PSI, PAR |

---

## Important Interpretive Notes

**System C (Calibrated Oracle):** System C is a stress-test oracle calibrated to reproduce published bias magnitudes (Veldanda et al., 2025). It is not a study of commercial LLM behaviour. Results from System C demonstrate HireAudit's detection capability, not the behaviour of any real product.

**CBRS:** The Composite Bias Risk Score is an ordinal risk-band triage tool. Cardinal CBRS values (e.g., 49.9) should not be interpreted as ratio-scale measurements of bias magnitude.

**ECS:** The Explainability Consistency Score is formally defined in the scorecard but its automated NLP implementation is deferred to future work. Current audit reports use a structured qualitative ECS assessment.

---

## Citation

```bibtex
@inproceedings{hireaudit2026,
  title     = {HireAudit: A Standardised Post-Deployment Framework for Intersectional Bias Auditing of AI-Driven Hiring Systems},
  booktitle = {Proceedings of the 4th International Conference on Frontiers of Artificial Intelligence, Ethics, and Multidisciplinary Applications (FAIEMA 2026)},
  publisher = {Springer},
  year      = {2026}
}
```

---

## License

MIT License. See `LICENSE` for details.

---

## Ethical Use

HireAudit is designed for independent bias auditing to promote fairness in AI-driven hiring. Misuse to game audit results, circumvent anti-discrimination obligations, or develop discriminatory systems is explicitly contrary to the framework's purpose. See Section 4.6 of the paper for dual-use risk discussion.
