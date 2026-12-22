import { useEffect, useState } from 'react';
import type { ChangeEvent, FormEvent } from 'react';
import { Camera, Eye, ShieldAlert, UploadCloud } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import {
  fetchEyeAnalysisStatus,
  uploadEyeImageForAnalysis,
} from '../services/eyeAnalysisApi';
import { isApiConfigured } from '../services/predictionApi';
import type { EyeAnalysisResponse, EyeAnalysisStatusResponse } from '../types/research';
import styles from './ResearchPages.module.css';

export function EyeAnalysisPage() {
  const [status, setStatus] = useState<EyeAnalysisStatusResponse | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<EyeAnalysisResponse | null>(null);

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    fetchEyeAnalysisStatus(controller.signal)
      .then((res) => setStatus(res))
      .catch(() => setStatus(null));
    return () => controller.abort();
  }, []);

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setSelectedFile(file);
    setErrorMsg(null);
    setAnalysisResult(null);
  };

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!selectedFile) {
      setErrorMsg('Please select a JPEG, PNG, or WEBP eye image first.');
      return;
    }
    setUploading(true);
    setErrorMsg(null);
    try {
      const res = await uploadEyeImageForAnalysis(selectedFile);
      setAnalysisResult(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Eye image validation failed.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module 6 — Computer Vision Research (Experimental)"
        title="Eye Image (Sclera) Analysis"
        subtitle="Targets the visible sclera (white of the eye) while excluding the dark iris. Enforces image quality & lighting validation and stays strictly experimental until clinical sclera weights are trained."
      />

      <DisclaimerBanner compact />

      <StatusAlert
        variant="info"
        title={
          status?.trained_model_available
            ? 'Experimental Sclera Checkpoint Active'
            : 'Experimental Mode: Quality & Sclera ROI Validation Only (Trained Classifier Not Bundled)'
        }
      >
        <p>
          <strong>Architecture:</strong>{' '}
          {status?.model_architecture ??
            'MobileNetV2 / EfficientNet-B0 (Transfer Learning Template — Untrained)'}
          <br />
          <strong>Dataset Status:</strong>{' '}
          {status?.dataset_status ??
            'No licensed clinical sclera dataset bundled yet; see computer_vision/datasets/ACQUISITION_AND_ANNOTATION_PLAN.md.'}
        </p>
      </StatusAlert>

      <div className={styles.twoCol}>
        <section className="card" aria-labelledby="eye-upload-heading">
          <h2
            id="eye-upload-heading"
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
          >
            <Camera size={20} color="var(--color-teal-primary)" aria-hidden="true" />
            Upload Eye Photograph for Quality &amp; Sclera ROI Check
          </h2>

          {errorMsg ? (
            <StatusAlert variant="error" title="Image Validation Error">
              <p>{errorMsg}</p>
            </StatusAlert>
          ) : null}

          <form onSubmit={handleSubmit} className={styles.section} style={{ marginTop: '0.75rem' }}>
            <div className={styles.filterField}>
              <label htmlFor="eye-image-input" className={styles.filterLabel}>
                Eye Photograph (JPEG, PNG, WEBP • Min 128×128 px • Max 8 MB)
              </label>
              <input
                id="eye-image-input"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className={styles.controlInput}
                onChange={handleFileChange}
              />
            </div>

            <div>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={uploading || !selectedFile}
              >
                <UploadCloud size={17} aria-hidden="true" />
                {uploading ? 'Inspecting Image...' : 'Run Quality & Sclera ROI Check'}
              </button>
            </div>
          </form>

          <p className={styles.mutedText} style={{ marginTop: '0.85rem' }}>
            <ShieldAlert
              size={15}
              style={{ verticalAlign: 'text-bottom', marginRight: '0.35rem' }}
              aria-hidden="true"
            />
            An eye image cannot diagnose jaundice or measure serum bilirubin (mg/dL) from camera
            pixels. Avoid uploading personal identifiable faces.
          </p>
        </section>

        <section className="card" aria-labelledby="eye-workflow-heading">
          <h2
            id="eye-workflow-heading"
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
          >
            <Eye size={20} color="var(--color-teal-primary)" aria-hidden="true" />
            Sclera Processing Pipeline
          </h2>
          <ol className={styles.list}>
            <li>
              Format, size (<code>&le; 8 MB</code>), integrity, and resolution (
              <code>&ge; 128&times;128</code>) verification.
            </li>
            <li>Ambient lighting check (`Y` luminance threshold &amp; overexposure glare warnings).</li>
            <li>
              <strong>Sclera ROI isolation</strong> over bright central ocular pixels (explicitly
              excluding dark pupil/iris colors).
            </li>
            <li>
              Trained classifier gate (`predicted_class: null` until licensed clinical data trains
              the CNN backbone).
            </li>
          </ol>
        </section>
      </div>

      {analysisResult ? (
        <section className="card" aria-labelledby="eye-telemetry-heading">
          <h2 id="eye-telemetry-heading" style={{ marginBottom: '0.75rem' }}>
            Image Quality &amp; Sclera ROI Inspection Output
          </h2>
          <div className={styles.twoCol}>
            <div>
              <h3>Quality &amp; Lighting Report</h3>
              <ul className={styles.list}>
                <li>
                  <strong>Format &amp; Size:</strong>{' '}
                  <code>{analysisResult.quality_report.image_format}</code> (
                  {analysisResult.quality_report.width}×{analysisResult.quality_report.height} px)
                </li>
                <li>
                  <strong>Mean Luminance:</strong>{' '}
                  <code>{analysisResult.quality_report.mean_luminance}</code> (
                  {analysisResult.quality_report.lighting_assessment})
                </li>
                {analysisResult.quality_report.warnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </div>

            <div>
              <h3>Sclera Candidate Telemetry (Non-Diagnostic)</h3>
              <ul className={styles.list}>
                <li>
                  <strong>Classifier Status:</strong>{' '}
                  <code>{analysisResult.experimental_status}</code> (Trained Model:{' '}
                  <code>{String(analysisResult.trained_model_available)}</code>)
                </li>
                <li>
                  <strong>Bright Sclera ROI Coverage:</strong>{' '}
                  <code>
                    {(analysisResult.sclera_roi_report.roi_candidate_fraction * 100).toFixed(1)}%
                  </code>
                </li>
                <li>
                  <strong>Mean ROI RGB / Yellow-Blue Proxy:</strong>{' '}
                  <code>{analysisResult.sclera_roi_report.mean_rgb.join(', ')}</code> (ratio{' '}
                  <code>{analysisResult.sclera_roi_report.yellow_to_blue_ratio_proxy}</code>)
                </li>
                <li>{analysisResult.sclera_roi_report.roi_note}</li>
              </ul>
            </div>
          </div>
          <p className={styles.mutedText} style={{ marginTop: '0.85rem' }}>
            {analysisResult.disclaimer}
          </p>
        </section>
      ) : null}
    </div>
  );
}
