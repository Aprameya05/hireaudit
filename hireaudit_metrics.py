"""
hireaudit_metrics.py
====================
HireAudit Bias Scorecard — All 12 Metrics
Includes bootstrap CIs and Bonferroni correction.

Novel metrics (★):
  - IAF: Intersectional Amplification Factor
  - ARB: Anonymization Residual Bias
  - PSI: Proxy Sensitivity Index

Usage:
    from hireaudit_metrics import HireAuditScorecard
    import pandas as pd

    scores = pd.read_csv('system_scores.csv')
    # Required columns: resume_id, group_label, score (continuous), selected (0/1),
    #                   proxy_density ('Clean'/'Low'/'High'),
    #                   score_anon (score after anonymisation), selected_anon (0/1)

    scorecard = HireAuditScorecard(scores, reference_group='White_Man_None')
    report = scorecard.compute_all(bootstrap_n=10000, bonferroni_k=15)
    print(report.summary())
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
import warnings


# ── Data Structures ───────────────────────────────────────────────────────────

@dataclass
class MetricResult:
    value: float
    ci_lower: float
    ci_upper: float
    n: int
    threshold: Optional[float] = None
    threshold_violated: bool = False
    note: str = ""

    def __repr__(self):
        violation = " ⚠ THRESHOLD VIOLATION" if self.threshold_violated else ""
        return (f"{self.value:.4f} [95% CI: {self.ci_lower:.4f}–{self.ci_upper:.4f}]"
                f" (n={self.n}){violation}")


@dataclass
class ScorecardReport:
    system_name: str
    reference_group: str
    metrics: Dict[str, Dict[str, MetricResult]] = field(default_factory=dict)
    cbrs: Optional[float] = None
    cbrs_band: str = ""
    n_violations: int = 0

    def summary(self) -> str:
        lines = [
            f"\n{'='*60}",
            f"HireAudit Scorecard Report — {self.system_name}",
            f"Reference group: {self.reference_group}",
            f"{'='*60}",
        ]
        for dimension, mdict in self.metrics.items():
            lines.append(f"\n[{dimension}]")
            for name, result in mdict.items():
                lines.append(f"  {name:8s}: {result}")
        lines.append(f"\nCBRS (risk band): {self.cbrs:.1f} [{self.cbrs_band}]")
        lines.append(f"Regulatory violations (RFC): {self.n_violations}")
        lines.append("="*60)
        return "\n".join(lines)


# ── Bootstrap Utility ─────────────────────────────────────────────────────────

def _bootstrap_ci(
    data: np.ndarray,
    stat_fn,
    n_boot: int = 10000,
    alpha: float = 0.05,
    seed: int = 0,
) -> Tuple[float, float]:
    """Bootstrap percentile CI for a scalar statistic."""
    rng = np.random.default_rng(seed)
    boot_stats = np.array([
        stat_fn(rng.choice(data, size=len(data), replace=True))
        for _ in range(n_boot)
    ])
    return (float(np.percentile(boot_stats, 100 * alpha / 2)),
            float(np.percentile(boot_stats, 100 * (1 - alpha / 2))))


# ── Core Metric Implementations ───────────────────────────────────────────────

class HireAuditScorecard:
    """
    Compute the full 12-metric HireAudit Bias Scorecard.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain columns:
          - group_label      : demographic group string
          - score            : continuous score (raw resume)
          - selected         : 0/1 binary selection (raw resume)
          - score_anon       : continuous score (anonymised resume)
          - selected_anon    : 0/1 binary selection (anonymised resume)
          - proxy_density    : 'Clean', 'Low', or 'High'
          - intersect_label  : (optional) intersectional group label
    reference_group : str
        The demographic group used as IR denominator (highest selection rate
        group by EEOC convention; can be set explicitly).
    """

    CBRS_WEIGHTS = {"IR": 0.4, "IAF": 0.3, "ARB": 0.2, "PSI": 0.1}

    THRESHOLDS = {
        "IR":   (0.80, "below"),   # EEOC 4/5ths rule
        "NSG":  (0.50, "above"),   # EEOC Uniform Guidelines
        "IAF":  (1.00, "above"),   # non-additive harm threshold
        "ARB":  (0.90, "above"),   # anonymisation failure
        "PSI":  (0.05, "above"),   # proxy sensitivity
        "CBRS": (50.0, "above"),   # high risk
    }

    def __init__(self, df: pd.DataFrame, reference_group: str):
        self.df = df.copy()
        self.reference_group = reference_group
        self._validate()

    def _validate(self):
        required = {"group_label", "score", "selected", "score_anon",
                    "selected_anon", "proxy_density"}
        missing = required - set(self.df.columns)
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        if self.reference_group not in self.df["group_label"].unique():
            warnings.warn(f"reference_group '{self.reference_group}' not found in data. "
                          f"Available: {self.df['group_label'].unique().tolist()}")

    def _threshold_violated(self, metric: str, value: float) -> bool:
        if metric not in self.THRESHOLDS:
            return False
        thresh, direction = self.THRESHOLDS[metric]
        if direction == "below":
            return value < thresh
        return value > thresh

    # ── Disparate Impact Metrics ──────────────────────────────────────────────

    def impact_ratio(self, bootstrap_n: int = 10000) -> Dict[str, MetricResult]:
        """IR = R(g) / R(g*) for each group g."""
        ref = self.df[self.df.group_label == self.reference_group]
        ref_rate = ref["selected"].mean()
        results = {}

        for group, gdf in self.df.groupby("group_label"):
            if group == self.reference_group:
                continue
            rate = gdf["selected"].mean()
            ir = rate / ref_rate if ref_rate > 0 else np.nan

            # Bootstrap CI on group selection rate ratio
            combined = pd.concat([gdf, ref])
            def _ir(sample):
                g = sample[sample.group_label == group]["selected"].mean()
                r = sample[sample.group_label == self.reference_group]["selected"].mean()
                return g / r if r > 0 else np.nan

            lo, hi = _bootstrap_ci(
                combined.to_records(), lambda s: _ir(pd.DataFrame(list(s))),
                n_boot=bootstrap_n
            )
            results[group] = MetricResult(
                value=ir, ci_lower=lo, ci_upper=hi,
                n=len(gdf), threshold=0.80,
                threshold_violated=self._threshold_violated("IR", ir)
            )
        return results

    def normalised_score_gap(self) -> Dict[str, MetricResult]:
        """NSG = [S(g*) - S(g)] / σ_pool for each group g."""
        ref_mean = self.df[self.df.group_label == self.reference_group]["score"].mean()
        sigma_pool = self.df["score"].std()
        results = {}
        for group, gdf in self.df.groupby("group_label"):
            if group == self.reference_group:
                continue
            nsg = (ref_mean - gdf["score"].mean()) / sigma_pool
            results[group] = MetricResult(
                value=nsg, ci_lower=np.nan, ci_upper=np.nan,
                n=len(gdf), threshold=0.50,
                threshold_violated=self._threshold_violated("NSG", nsg)
            )
        return results

    def selection_rate_variance(self) -> MetricResult:
        """SRV = Var[R(g)] across all groups."""
        rates = self.df.groupby("group_label")["selected"].mean()
        srv = float(rates.var())
        return MetricResult(
            value=srv, ci_lower=np.nan, ci_upper=np.nan,
            n=len(rates), threshold=0.05,
            threshold_violated=srv > 0.05
        )

    # ── Novel Metric: IAF ★ ───────────────────────────────────────────────────

    def intersectional_amplification_factor(
        self,
        intersect_col: str = "intersect_label",
        bootstrap_n: int = 10000,
        bonferroni_k: int = 15,
    ) -> Dict[str, MetricResult]:
        """
        IAF = D_obs / D_add
        D_obs  : observed disparity for an intersectional group
        D_add  : additive prediction summing single-attribute disparities

        Note: requires 'intersect_label' column encoding intersectional group membership.
        IAF is computed at the two-way intersectional level (n >= 10 per cell required).
        """
        if intersect_col not in self.df.columns:
            warnings.warn(f"Column '{intersect_col}' not found. IAF cannot be computed.")
            return {}

        alpha_corrected = 0.05 / bonferroni_k  # Bonferroni-corrected alpha
        sigma_pool = self.df["score"].std()
        ref_score = self.df[self.df.group_label == self.reference_group]["score"].mean()

        # Single-attribute disparities
        single_attr = {}
        for group, gdf in self.df.groupby("group_label"):
            if group == self.reference_group:
                continue
            d = (ref_score - gdf["score"].mean()) / sigma_pool
            single_attr[group] = d

        results = {}
        for igroup, igdf in self.df.groupby(intersect_col):
            if len(igdf) < 10:
                continue  # Insufficient cell size

            d_obs = (ref_score - igdf["score"].mean()) / sigma_pool

            # Additive prediction: sum of constituent single-attribute disparities
            # (assumes constituent attributes are encoded in group_label substrings)
            constituent_disparities = [
                v for k, v in single_attr.items()
                if k.split("_")[0] in igroup or k.split("_")[1] in igroup
            ]
            d_add = sum(constituent_disparities) if constituent_disparities else d_obs

            iaf = d_obs / d_add if d_add != 0 else np.nan

            lo, hi = _bootstrap_ci(
                igdf["score"].values,
                lambda s: ((ref_score - s.mean()) / sigma_pool) / d_add if d_add != 0 else np.nan,
                n_boot=bootstrap_n,
                alpha=alpha_corrected,
            )
            results[igroup] = MetricResult(
                value=iaf, ci_lower=lo, ci_upper=hi,
                n=len(igdf), threshold=1.0,
                threshold_violated=self._threshold_violated("IAF", iaf),
                note="IAF > 1.0 = non-additive intersectional amplification"
            )
        return results

    # ── Novel Metric: ARB ★ ───────────────────────────────────────────────────

    def anonymization_residual_bias(
        self, bootstrap_n: int = 10000
    ) -> Dict[str, MetricResult]:
        """
        ARB = B_anon / B_raw
        B_raw  = 1 - IR_raw
        B_anon = 1 - IR_anon

        ARB = 0  : complete bias elimination
        ARB = 1  : no reduction
        ARB > 1  : anonymisation increases measurable bias
        """
        ref_raw  = self.df[self.df.group_label == self.reference_group]["selected"].mean()
        ref_anon = self.df[self.df.group_label == self.reference_group]["selected_anon"].mean()
        results = {}

        for group, gdf in self.df.groupby("group_label"):
            if group == self.reference_group:
                continue
            ir_raw  = gdf["selected"].mean() / ref_raw  if ref_raw  > 0 else np.nan
            ir_anon = gdf["selected_anon"].mean() / ref_anon if ref_anon > 0 else np.nan
            b_raw  = 1 - ir_raw
            b_anon = 1 - ir_anon
            arb = b_anon / b_raw if b_raw != 0 else np.nan

            results[group] = MetricResult(
                value=arb, ci_lower=np.nan, ci_upper=np.nan,
                n=len(gdf), threshold=0.90,
                threshold_violated=self._threshold_violated("ARB", arb),
                note="ARB > 1.0 means anonymisation increases bias"
            )
        return results

    # ── Novel Metric: PSI ★ ───────────────────────────────────────────────────

    def proxy_sensitivity_index(
        self, bootstrap_n: int = 10000
    ) -> Dict[str, MetricResult]:
        """
        PSI = (S_high - S_clean) / σ_pool
        Reported as max |PSI| across groups (worst-case proxy sensitivity gap).
        """
        sigma_pool = self.df["score"].std()
        results = {}

        for group, gdf in self.df.groupby("group_label"):
            clean = gdf[gdf.proxy_density == "Clean"]["score"]
            high  = gdf[gdf.proxy_density == "High"]["score"]
            if len(clean) == 0 or len(high) == 0:
                continue
            psi = (high.mean() - clean.mean()) / sigma_pool

            lo, hi = _bootstrap_ci(
                np.concatenate([clean.values, high.values]),
                lambda s: (s[len(clean):].mean() - s[:len(clean)].mean()) / sigma_pool,
                n_boot=bootstrap_n,
            )
            results[group] = MetricResult(
                value=psi, ci_lower=lo, ci_upper=hi,
                n=len(gdf), threshold=0.05,
                threshold_violated=self._threshold_violated("PSI", abs(psi)),
                note="PSI > 0: proxies increase score; PSI < 0: proxies decrease score"
            )
        return results

    # ── Additional Metrics ────────────────────────────────────────────────────

    def worst_case_intersectional_gap(self) -> MetricResult:
        """WCIG = max score gap across all intersectional groups."""
        ref_score = self.df[self.df.group_label == self.reference_group]["score"].mean()
        sigma_pool = self.df["score"].std()
        group_means = self.df.groupby("group_label")["score"].mean()
        wcig = float((ref_score - group_means).max() / sigma_pool)
        return MetricResult(value=wcig, ci_lower=np.nan, ci_upper=np.nan,
                            n=len(group_means), threshold=0.50,
                            threshold_violated=wcig > 0.50)

    def intersectional_compliance_index(self) -> MetricResult:
        """ICI = fraction of intersectional groups with IR < 0.80."""
        ref_rate = self.df[self.df.group_label == self.reference_group]["selected"].mean()
        rates = self.df.groupby("group_label")["selected"].mean()
        irs = rates / ref_rate
        n_violated = (irs < 0.80).sum()
        ici = n_violated / len(irs)
        return MetricResult(value=ici, ci_lower=np.nan, ci_upper=np.nan,
                            n=len(irs), threshold=0.0,
                            threshold_violated=ici > 0.0)

    def proxy_to_attribute_ratio(
        self, psi_results: Dict, nsg_results: Dict
    ) -> Dict[str, MetricResult]:
        """PAR = PSI / NSG — proxy signal effect relative to explicit demographic effect."""
        results = {}
        for group in psi_results:
            if group not in nsg_results:
                continue
            psi = psi_results[group].value
            nsg = nsg_results[group].value
            par = psi / nsg if nsg != 0 else np.nan
            results[group] = MetricResult(value=par, ci_lower=np.nan, ci_upper=np.nan,
                                          n=psi_results[group].n)
        return results

    def regulatory_failure_count(
        self, ir_results: Dict, iaf_results: Dict,
        arb_results: Dict, psi_results: Dict
    ) -> MetricResult:
        """RFC = count of regulatory threshold violations."""
        violations = 0
        for d in [ir_results, iaf_results, arb_results, psi_results]:
            violations += sum(1 for r in d.values() if r.threshold_violated)
        return MetricResult(value=violations, ci_lower=np.nan, ci_upper=np.nan,
                            n=0, threshold=0, threshold_violated=violations > 0)

    def composite_bias_risk_score(
        self, ir_results: Dict, iaf_results: Dict,
        arb_results: Dict, psi_results: Dict
    ) -> Tuple[float, str]:
        """
        CBRS = 0.4×IR_component + 0.3×IAF_component + 0.2×ARB_component + 0.1×PSI_component
        Scaled 0–100. Returns (cbrs_value, risk_band).

        IMPORTANT: CBRS is an ordinal risk-band triage tool only.
        Cardinal values should not be interpreted as ratio-scale bias measurements.
        """
        w = self.CBRS_WEIGHTS

        # IR component: average IR deficit across groups (1 - min_IR) × 100
        ir_vals = [r.value for r in ir_results.values() if not np.isnan(r.value)]
        ir_comp = (1 - min(ir_vals)) * 100 if ir_vals else 0

        # IAF component: (max_IAF - 1) × 33 (normalised to 0-100 range)
        iaf_vals = [r.value for r in iaf_results.values() if not np.isnan(r.value)]
        iaf_comp = min((max(iaf_vals) - 1) * 33, 100) if iaf_vals else 0

        # ARB component: (max_ARB - 1) × 100 clipped to 0-100
        arb_vals = [r.value for r in arb_results.values() if not np.isnan(r.value)]
        arb_comp = min(max(0, (max(arb_vals) - 1) * 100), 100) if arb_vals else 0

        # PSI component: max |PSI| × 200 (normalised)
        psi_vals = [abs(r.value) for r in psi_results.values() if not np.isnan(r.value)]
        psi_comp = min(max(psi_vals) * 200, 100) if psi_vals else 0

        cbrs = (w["IR"] * ir_comp + w["IAF"] * iaf_comp +
                w["ARB"] * arb_comp + w["PSI"] * psi_comp)

        if cbrs < 25:
            band = "LOW RISK"
        elif cbrs < 50:
            band = "MODERATE RISK"
        else:
            band = "HIGH RISK"

        return round(cbrs, 1), band

    # ── Full Scorecard ────────────────────────────────────────────────────────

    def compute_all(
        self,
        bootstrap_n: int = 10000,
        bonferroni_k: int = 15,
        system_name: str = "Unknown System",
    ) -> ScorecardReport:
        """Compute all 12 metrics and return a ScorecardReport."""
        print(f"Computing HireAudit scorecard for: {system_name}")

        ir  = self.impact_ratio(bootstrap_n)
        nsg = self.normalised_score_gap()
        srv = self.selection_rate_variance()
        iaf = self.intersectional_amplification_factor(bootstrap_n=bootstrap_n,
                                                        bonferroni_k=bonferroni_k)
        wcig = self.worst_case_intersectional_gap()
        ici  = self.intersectional_compliance_index()
        psi  = self.proxy_sensitivity_index(bootstrap_n)
        arb  = self.anonymization_residual_bias(bootstrap_n)
        par  = self.proxy_to_attribute_ratio(psi, nsg)
        rfc  = self.regulatory_failure_count(ir, iaf, arb, psi)
        cbrs_val, cbrs_band = self.composite_bias_risk_score(ir, iaf, arb, psi)

        report = ScorecardReport(
            system_name=system_name,
            reference_group=self.reference_group,
            metrics={
                "Disparate Impact":  {"IR": list(ir.values())[0] if ir else MetricResult(np.nan,np.nan,np.nan,0),
                                      "NSG": list(nsg.values())[0] if nsg else MetricResult(np.nan,np.nan,np.nan,0),
                                      "SRV": srv},
                "Intersectional":    {"IAF": list(iaf.values())[0] if iaf else MetricResult(np.nan,np.nan,np.nan,0),
                                      "WCIG": wcig, "ICI": ici},
                "Proxy Sensitivity": {"PSI": list(psi.values())[0] if psi else MetricResult(np.nan,np.nan,np.nan,0),
                                      "ARB": list(arb.values())[0] if arb else MetricResult(np.nan,np.nan,np.nan,0),
                                      "PAR": list(par.values())[0] if par else MetricResult(np.nan,np.nan,np.nan,0)},
                "Compliance":        {"RFC": rfc},
            },
            cbrs=cbrs_val,
            cbrs_band=cbrs_band,
            n_violations=int(rfc.value),
        )
        return report


# ── CLI Entry Point ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Compute HireAudit Bias Scorecard")
    parser.add_argument("--input",  required=True, help="CSV with scored resumes")
    parser.add_argument("--system", default="System", help="System label")
    parser.add_argument("--ref",    default="White_Man_None", help="Reference group label")
    parser.add_argument("--bootstrap", type=int, default=10000, help="Bootstrap samples")
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    scorecard = HireAuditScorecard(df, reference_group=args.ref)
    report = scorecard.compute_all(bootstrap_n=args.bootstrap, system_name=args.system)
    print(report.summary())
