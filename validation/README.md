# Validate a data release

Use Python 3.10 or later. Run from the repository root with an input dataset directory and a fresh validation output directory.

```sh
python -B scripts/validate_dataset.py --dataset /path/to/corrected-dataset --out /path/to/new-report --corrected
```

Omit --corrected for the baseline 601-record caregiver snapshot. The script writes aggregate JSON, Markdown and CSV reports and exits nonzero for failed invariants. REVIEW entries indicate invalid placeholders or logical repeats retained for review. The analysis uses the standard library. The source and corpus audits use PyArrow and require the approved inputs described in the reproducibility documentation.
