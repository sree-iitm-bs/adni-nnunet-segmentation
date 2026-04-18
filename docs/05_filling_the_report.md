# Step 5 — Finishing the Word report

Everything in `report/ADNI_nnUNet_Report.docx` is pre-written for you except the parts that depend on **your actual numbers and figures**. Those are flagged with red italic placeholders like `[INSERT …]`.

## What to fill, in order

1. **Title page** — your name, course title, institution, supervisor.

2. **Abstract — last sentences.** Paste the headline finding once you have it. Example: "Bilateral hippocampal volume was significantly reduced in AD (mean 4.21 ± 0.34) compared with CN (5.65 ± 0.41), p < 0.001, η² = 0.71."

3. **§2.1 Data — N / age / sex table.** Filter your `ADNIMERGE.csv` to the subjects you actually used:
   ```python
   import pandas as pd
   adni = pd.read_csv('~/adni-data/ADNIMERGE.csv', low_memory=False)
   used = pd.read_csv('data/labels/manifest_with_labels.csv')['subject_id'].unique()
   sub = adni[adni['PTID'].isin(used)].drop_duplicates('PTID')
   print(sub.groupby('DX_bl').agg(
       N=('PTID', 'nunique'),
       age_mean=('AGE', 'mean'),
       age_sd=('AGE', 'std'),
       male=('PTGENDER', lambda s: (s == 'Male').sum()),
       female=('PTGENDER', lambda s: (s == 'Female').sum()),
   ))
   ```
   Type those numbers into the table.

4. **§3.1 Segmentation Quality — Figure 1.** Insert `sample_segmentation.png` from the Kaggle outputs. Caption it: *"Representative axial slice from the test set with the predicted 10-ROI segmentation overlaid."*

5. **§3.2 Volumetric Comparison — results table.** Open `figures/stats_summary.csv` (downloaded from Kaggle) in Excel. Fill the table from the `<group>_mean`, `<group>_sd`, and `p_value` columns. Format numbers to 3 decimal places.

6. **§3.2 — Figures 2 and 3.**
   * Figure 2: insert the box plots. Insert each `box_<roi>.png` (or paste them into one composite figure in PowerPoint and screenshot it).
   * Figure 3: insert `effect_size_heatmap.png`.

7. **§3.3 Key Observations.** The bullets are written for typical ADNI results. **Verify they match your actual numbers** before keeping them. Rewrite or remove anything that doesn't.

8. **§4.2 Limitations.** Already accurate — leave as is unless your supervisor wants something specific.

9. **References.** Already included. Add any extras your supervisor mentioned.

## ADNI acknowledgement (REQUIRED)

ADNI's policy requires the following text in any publication. Add it as a footnote or to the Acknowledgements section:

> Data used in the preparation of this article were obtained from the Alzheimer's Disease Neuroimaging Initiative (ADNI) database (adni.loni.usc.edu). As such, the investigators within the ADNI contributed to the design and implementation of ADNI and/or provided data but did not participate in analysis or writing of this report. A complete listing of ADNI investigators can be found at: http://adni.loni.usc.edu/wp-content/uploads/how_to_apply/ADNI_Acknowledgement_List.pdf
>
> ADNI is funded by the National Institute on Aging, the National Institute of Biomedical Imaging and Bioengineering, and through generous contributions from the private sector and non-profit organisations.

## Final pass

* Run a spell-checker.
* Make sure every figure has a caption ("Figure 1: …").
* Make sure every table has a caption above it ("Table 1: …").
* Page-number the document (Insert → Page Number).
* Export a PDF (`File → Save As → PDF`) so the formatting can't break in transit.

## If your stats don't show what the report claims

The report bullets assume the canonical pattern (smaller hippocampus in AD, larger ventricles in AD, MCI intermediate). If your run shows something different — e.g., not significant — that's still a **valid result** to report. Edit §3.3 honestly:

* "Hippocampal volume showed a non-significant trend toward reduction in AD (p = 0.12), likely reflecting the modest sample size (n = 30)."

Reviewers respect honest negative results far more than overclaiming.
