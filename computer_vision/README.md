# Computer Vision Research Module — Sclera Discoloration Analysis (Experimental)

> **Research Boundary:** Targets the visible sclera (white region of the eye), **never** iris color. Does **not** measure serum bilirubin concentrations or diagnose clinical jaundice. Any experimental model requires a verified, properly licensed clinical eye dataset before training weights are enabled.

## Directory Structure
- `datasets/` — Data acquisition instructions & verification manifests (no unverified scraped internet images)
- `notebooks/` — Google Colab sclera preprocessing / evaluation notebooks
- `src/` — Image quality checks, sclera ROI isolation, preprocessing & experimental inference interfaces
- `models/` — Trained weight manifests / checkpoints (if licensed dataset trained)
- `evaluation/` — Lighting-condition, confusion-matrix, and precision/recall/ROC-AUC metrics
