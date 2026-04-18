"""
adni_nnunet.stats
-----------------
AD vs MCI vs CN statistical analysis on per-ROI volumes:
  - ANOVA / Kruskal–Wallis
  - Tukey HSD post-hoc
  - eta^2 effect size
  - box + strip plots per ROI
  - effect-size heatmap
  - Markdown summary you can paste into the Word report
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats as sstats
from statsmodels.stats.multicomp import pairwise_tukeyhsd

from . import load_label_map


def _eta_squared(groups: list[np.ndarray]) -> float:
    concat = np.concatenate(groups)
    grand = concat.mean()
    ss_between = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    ss_total = float(((concat - grand) ** 2).sum())
    return ss_between / ss_total if ss_total > 0 else float("nan")


def run(volumes_csv: Path, out_dir: Path) -> Path:
    cfg = load_label_map()
    groups_order = cfg["groups"]
    palette = cfg["palette"]
    rois = [name for name in cfg["labels"] if name != "background"]

    df = pd.read_csv(volumes_csv)
    df = df[df["diagnosis"].isin(groups_order)]
    out_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    md = ["# AD vs MCI vs CN — Volumetric Analysis\n"]

    for roi in rois:
        col = f"{roi}_norm"
        if col not in df.columns:
            continue
        groups = [df.loc[df["diagnosis"] == g, col].dropna().values
                  for g in groups_order]
        if any(len(g) < 2 for g in groups):
            continue

        normal = all(
            sstats.shapiro(g).pvalue > 0.05
            for g in groups if 3 <= len(g) <= 5000
        )
        if normal:
            stat, p = sstats.f_oneway(*groups)
            test = "ANOVA"
        else:
            stat, p = sstats.kruskal(*groups)
            test = "Kruskal-Wallis"
        eta = _eta_squared(groups)

        results.append({
            "ROI": roi, "test": test, "stat": stat, "p_value": p,
            "eta_squared": eta,
            **{f"{groups_order[i]}_mean": groups[i].mean() for i in range(3)},
            **{f"{groups_order[i]}_sd":   groups[i].std(ddof=1) for i in range(3)},
        })

        # Plot
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.boxplot(
            data=df, x="diagnosis", y=col,
            order=groups_order, palette=palette, ax=ax,
            showfliers=False, width=0.55,
        )
        sns.stripplot(
            data=df, x="diagnosis", y=col,
            order=groups_order, color="black",
            ax=ax, size=3.5, alpha=0.6, jitter=0.15,
        )
        sig = "***" if p < 0.001 else ("**" if p < 0.01 else
                                       ("*" if p < 0.05 else "ns"))
        ax.set_title(f"{roi.replace('_',' ')}  ({test} p={p:.3g} {sig})")
        ax.set_xlabel("Diagnosis")
        ax.set_ylabel("Volume / ICV  (×10⁻³)")
        plt.tight_layout()
        fig.savefig(out_dir / f"box_{roi}.png", dpi=160)
        plt.close(fig)

        tuk = pairwise_tukeyhsd(
            endog=df[col].dropna().values,
            groups=df.loc[df[col].notna(), "diagnosis"].values,
            alpha=0.05,
        )
        (out_dir / f"tukey_{roi}.txt").write_text(str(tuk))

        md.append(
            f"### {roi.replace('_',' ')}\n"
            f"- {test}: stat = {stat:.3f}, p = {p:.4g}, η² = {eta:.3f}\n"
            + "".join(
                f"- {groups_order[i]}: {groups[i].mean():.3f} ± "
                f"{groups[i].std(ddof=1):.3f}\n"
                for i in range(3)
            )
        )

    res_df = pd.DataFrame(results)
    res_df.to_csv(out_dir / "stats_summary.csv", index=False)

    if not res_df.empty:
        fig, ax = plt.subplots(figsize=(4, len(res_df) * 0.35 + 1))
        sns.heatmap(
            res_df.set_index("ROI")[["eta_squared"]],
            annot=True, fmt=".2f", cmap="rocket_r",
            cbar_kws={"label": "η²"}, ax=ax,
        )
        ax.set_title("Effect size (η²) — group differences")
        plt.tight_layout()
        fig.savefig(out_dir / "effect_size_heatmap.png", dpi=160)
        plt.close(fig)

    (out_dir / "summary.md").write_text("\n".join(md))
    print(f"Analysed {len(res_df)} ROIs → {out_dir}")
    return out_dir
