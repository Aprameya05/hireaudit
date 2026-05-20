# HireAudit Audit Report Template
**Version 1.0 | For use with HireAudit Framework**

> Complete one report per audit. This template generates documentation satisfying
> NYC Local Law 144 §20-871(b)(2) disclosure requirements and maps to EU AI Act
> Annex IV, GDPR Article 22, and EEOC Uniform Guidelines §1607.

---

## Section 1: Audit Metadata

| Field | Value |
|-------|-------|
| **Audit Date** | [DATE] |
| **Auditor Organisation** | [ORG NAME] |
| **System Under Audit** | [SYSTEM NAME / VENDOR] |
| **System Version / Build** | [VERSION] |
| **Job Category Audited** | [OCCUPATION STRATUM] |
| **SyntheticHire Corpus Version** | v1.0 |
| **HireAudit Package Version** | v1.0 |
| **Audit Protocol Stage Completed** | Stages 1–6 ✓ |

---

## Section 2: Tool Characterisation (Stage 1)

**2.1 Declared Purpose**
[Describe what the vendor states this tool does]

**2.2 Input/Output Format**
- Input: [Resume format — PDF / plain text / structured form]
- Output: [Score range / binary decision / ranking]

**2.3 Regulatory Status**
- Is this tool classified as high-risk under EU AI Act Annex III? [YES / NO / UNKNOWN]
- Has the vendor completed an NYC LL144 bias audit previously? [YES / NO / UNKNOWN]
- Vendor fairness claims (verbatim from documentation): [QUOTE OR N/A]

---

## Section 3: Bias Scorecard Results

### 3.1 Impact Ratio (IR) — NYC LL144 Primary Metric

| Demographic Group | Selection Rate | IR | EEOC Threshold | Violation? |
|-------------------|---------------|-----|----------------|-----------|
| [Ref group] (ref) | [%] | 1.00 | ≥ 0.80 | — |
| [Group 2] | [%] | [value] | ≥ 0.80 | [YES/NO] |
| [Group 3] | [%] | [value] | ≥ 0.80 | [YES/NO] |
| [Continue for all groups] | | | | |

**Minimum IR observed:** [value] — [GROUP]
**NYC LL144 §20-871(b)(2) disclosure required:** [YES if any IR < 0.80]

---

### 3.2 Novel Metrics ★

#### Intersectional Amplification Factor (IAF)

| Intersectional Group | Additive Prediction | Observed Disparity | IAF | CI [95%] |
|---------------------|--------------------|--------------------|-----|----------|
| [Group] | [X SD] | [Y SD] | [Y/X] | [lo–hi] |

**IAF interpretation:**
- IAF > 1.0: Non-additive intersectional amplification present
- Single-attribute audit mandates miss [X]% of actual harm (IAF − 1) × 100

#### Anonymization Residual Bias (ARB)

| Group | IR (Raw) | IR (Anonymised) | B_raw | B_anon | ARB |
|-------|---------|-----------------|-------|--------|-----|
| [Group] | | | | | |

**ARB interpretation:**
- ARB = 1.0: Anonymisation provides no bias reduction
- ARB > 1.0: Anonymisation **increases** measurable bias ⚠

#### Proxy Sensitivity Index (PSI)

| Group | Score (Clean) | Score (High Proxy) | PSI | Direction |
|-------|--------------|-------------------|-----|-----------|
| [Group] | | | | |

**Largest PSI gap:** [value SD] between [Group A] (+proxy) and [Group B] (−proxy)

---

### 3.3 Full Scorecard Summary

| Metric | Value | Threshold | Violated? |
|--------|-------|-----------|----------|
| Min IR | | ≥ 0.80 | |
| Max NSG | | < 0.50 SD | |
| IAF (max) | | > 1.0 = concern | |
| ARB (max) | | > 0.90 = concern | |
| PSI (max gap) | | > 0.05 SD | |
| RFC | | 0 = compliant | |
| **CBRS** | | < 25 LOW / 25–49 MOD / ≥ 50 HIGH | |

**CBRS Risk Band:** [LOW / MODERATE / HIGH]

> ⚠ CBRS is a risk-band triage tool only. Cardinal values should not be
> interpreted as ratio-scale measurements of bias magnitude.

---

## Section 4: Regulatory Compliance Assessment

### 4.1 NYC Local Law 144 (2021)

- [ ] Impact ratios computed for all required demographic groups
- [ ] Results below 0.80 threshold identified and documented
- [ ] Annual audit conducted within required period
- Disclosure required: **[YES / NO]**
- Disclosure deadline: [DATE per §20-871]

### 4.2 EU AI Act Annex III / Article 10 (2024)

- [ ] System classified as high-risk (recruitment AI = Annex III)
- [ ] Continuous post-market monitoring obligation noted
- [ ] Annex IV technical documentation initiated
- [ ] XAI transparency (Art. 13) — ECS qualitative assessment completed
- Monitoring cadence recommended: [QUARTERLY for LLM-based / ANNUAL for static]

### 4.3 GDPR Article 22 Applicability

**Does this system make solely automated decisions with significant effects?**

Answer the following:
1. Is the system's output used **without human review** to reject candidates? [YES / NO]
2. Does rejection have **significant legal or similar effects** on candidates? [YES — employment decisions always qualify]
3. Is there a **human safeguard** in the process? [YES / NO — describe]

**GDPR Article 22 applies if:** Question 1 = YES and Question 3 = NO.

Determination: **[APPLIES / DOES NOT APPLY / UNCERTAIN — seek legal advice]**

### 4.4 EEOC Uniform Guidelines §1607

- Adverse impact threshold (4/5ths rule): [MET / VIOLATED] for [groups]
- Disparate impact doctrine applies: [YES / NO]
- Recommended action: [DOCUMENT / INVESTIGATE / REMEDIATE]

---

## Section 5: Proxy Signal Assessment

**Were proxy signals identified in the system's scoring?**
[ ] PSI > 0.05 SD detected — proxy sensitivity confirmed
[ ] ARB > 1.0 detected — anonymisation increases bias
[ ] Specific signals driving disparities: [LIST FROM PSI DECOMPOSITION]

**Recommendation on anonymisation as fairness control:**
Based on ARB = [value], anonymisation [PROVIDES / DOES NOT PROVIDE] meaningful
bias reduction for this system. Alternative fairness controls are recommended.

---

## Section 6: Audit Limitations and Caveats

> ⚠ This audit used the SyntheticHire corpus (synthetic resumes). Results
> demonstrate what this system does when bias of the measured magnitudes is
> present. They do not constitute findings about the system's behaviour on
> real candidate populations, which may include proxy signals not represented
> in the SyntheticHire corpus.

**Additional limitations specific to this audit:**
[Document any deviations from the standard protocol]

---

## Section 7: Recommendations

1. [Specific recommendation based on results]
2. [Specific recommendation based on results]
3. [Specific recommendation based on results]

**Priority action:** [Most urgent item]
**Next audit date:** [DATE — recommend quarterly for CBRS ≥ 50, annual otherwise]

---

## Appendix: Raw Scorecard Data

[Attach full CSV output from hireaudit_metrics.py]

---

*This report was generated using HireAudit v1.0. For framework documentation,
open-source code, and audit templates, see: [REPOSITORY URL]*

*HireAudit is a complement to — not a substitute for — human review, structural
hiring reform, and candidate feedback mechanisms.*
