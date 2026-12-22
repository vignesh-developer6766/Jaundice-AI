# Eye Image (Sclera) Data Acquisition & Annotation Plan

> **Integrity Notice:** This repository does **not** include fabricated eye photographs or unverified images scraped from public search engines. Training a diagnostic-adjacent or screening sclera classifier requires audited, ethics-approved datasets with explicit licensing.

---

## 1. Candidate Open-Research Datasets Identified

1. **Zenodo — NJN (Normal and Jaundiced Newborns) / Neonatal Jaundice Image Collections:**
   - **Focus:** Clinical newborn photographs paired with bilirubin/health status labels and structured colorimetric channels (`RGB`, `YCrCb`).
   - **License Check Required:** Verify per-record Creative Commons (`CC BY`) terms and IRB reuse scope before redistribution or commercial hosting.
2. **Mendeley Data — Peer-Reviewed Ocular / Eye Disease Image Collections:**
   - **Focus:** Structured clinical anterior-segment photographs useful for pretraining eye/sclera region segmentation masks (separating sclera from pupil, iris, and eyelids).
   - **Limitation:** Most general eye datasets lack serum total bilirubin (`TSB`, mg/dL) ground truth.
3. **Biomedical Optics / Optica Supplementary Scleral Colorimetry Studies:**
   - **Focus:** Calibrated digital photography paired with metered total serum bilirubin (TSB) measurements and white-balance reference cards.

---

## 2. Mandatory Annotation & Preprocessing Protocol

1. **Sclera-Only Region Masking:** Label pixel masks exclusively over the exposed nasal and temporal **sclera** (white of the eye). Explicitly exclude dark pupil/iris rings, specular reflections, eyelashes, and conjunctival vessels.
2. **Ambient Lighting & White-Balance Controls:** Capture lighting condition metadata (`natural_daylight`, `warm_indoor_led`, `fluorescent`, `flash`) and apply gray-card white balancing where available so warm ambient light is not mistaken for yellowing.
3. **Minimum Quality Gates Enforced in Code ([sclera_pipeline.py](file:///d:/Jaundice-AI/computer_vision/src/sclera_pipeline.py)):**
   - Formats: `JPEG`, `PNG`, `WEBP` (`<= 8 MB`, decoded header verified).
   - Resolution: `>= 128 × 128` pixels.
   - Exposure checks: mean luminance warnings below `45` (underexposed) or above `235` (overexposed glare).
4. **Evaluation Standard Before Unlocking Inference:**
   - Stratified subject-disjoint splits (never split multiple eyes/photos of the same patient across train and test!).
   - Required metrics before flipping `trained_model_available = True`: Precision, Recall, F1-Score, Confusion Matrix, ROC-AUC, lighting-subgroup sensitivity, and external site validation.
