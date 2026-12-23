import type { PatientDataPayload, PredictionApiResponse } from './assessment';

export type ModelKey =
  | 'hybrid_ensemble'
  | 'logistic_regression'
  | 'random_forest'
  | 'xgboost'
  | 'stacking';

export const MODEL_OPTIONS: ReadonlyArray<{
  key: ModelKey;
  label: string;
  subtitle: string;
}> = [
  {
    key: 'hybrid_ensemble',
    label: 'Hybrid Soft-Voting Ensemble',
    subtitle: 'CV ROC-AUC weighted (LR 0.34, RF 0.33, XGB 0.33)',
  },
  {
    key: 'logistic_regression',
    label: 'Logistic Regression',
    subtitle: 'Scaled linear classifier with SMOTE training fold balancing',
  },
  {
    key: 'random_forest',
    label: 'Random Forest',
    subtitle: 'Tuned decision forest classifier (n_estimators=100)',
  },
  {
    key: 'xgboost',
    label: 'XGBoost',
    subtitle: 'Gradient boosted trees classifier (learning_rate=0.03)',
  },
  {
    key: 'stacking',
    label: 'Stacking',
    subtitle: 'Stacked classifier comparison model',
  },
];

export interface V1HealthResponse {
  status: string;
  application: string;
  api_version: string;
  baseline_model_loaded: boolean;
  research_models_loaded: Record<string, boolean>;
  selected_model_key?: ModelKey;
  model_version: string;
  shap_ready: boolean;
  analytics_data_available: boolean;
  analytics_source: string | null;
}

export interface V1PredictionResponse {
  project: string;
  predicted_class: 1 | 2;
  class_label: string;
  class_1_probability: number;
  probability_note: string;
  experimental_risk_band?: string;
  band_methodology_note?: string;
  model_key: string;
  model_version: string;
  prediction_timestamp: string;
  submitted_inputs: Record<string, number | string>;
  disclaimer: string;
}


export interface ModelStatusResponse {
  status: string;
  active_model_version: string;
  loaded_models: Record<string, boolean>;
  baseline_model_loaded: boolean;
  shap_ready: boolean;
  database_connected: boolean;
  registered_model_rows: number;
  total_predictions: number;
  total_errors: number;
  avg_response_time_ms: number;
  predictions_by_model: Record<string, number>;
  last_prediction_utc: string | null;
  drift_monitoring_status: string;
}

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: AuthUser;
}

export interface PatientSummary {
  id: number;
  patient_code: string;
  display_label: string;
  age: number | null;
  gender: string | null;
  notes: string | null;
  assessment_count: number;
  created_at: string;
}

export interface SavedPredictionSummary {
  id: number;
  predicted_class: number;
  class_label: string;
  class_1_probability: number;
  experimental_band: string;
  model_key: string;
  model_version: string;
  response_time_ms: number | null;
  shap_top_drivers: ShapContributionItem[];
  created_at: string;
}

export interface SavedAssessment {
  id: number;
  patient_id: number;
  age: number;
  gender: string;
  total_bilirubin: number;
  direct_bilirubin: number;
  alkaline_phosphotase: number;
  sgpt: number;
  sgot: number;
  total_proteins: number;
  albumin: number;
  ag_ratio: number;
  assessed_at: string;
  predictions: SavedPredictionSummary[];
}

export interface PatientHistoryPoint {
  assessment_id: number;
  assessed_at: string;
  total_bilirubin: number;
  direct_bilirubin: number;
  sgpt: number;
  sgot: number;
  albumin: number;
  class_1_probability: number | null;
}

export interface PatientHistoryResponse {
  patient: PatientSummary;
  assessments: SavedAssessment[];
  trend_series: PatientHistoryPoint[];
  disclaimer: string;
}


export interface EyeAnalysisStatusResponse {
  trained_model_available: boolean;
  model_architecture: string;
  dataset_status: string;
  experimental_status: string;
}

export interface EyeAnalysisResponse {
  experimental_status: string;
  trained_model_available: boolean;
  predicted_class: string | null;
  confidence: number | null;
  model_architecture: string;
  dataset_status: string;
  quality_report: {
    image_format: string;
    width: number;
    height: number;
    file_size_bytes: number;
    mean_luminance: number;
    lighting_assessment: string;
    warnings: string[];
  };
  sclera_roi_report: {
    roi_candidate_fraction: number;
    mean_rgb: number[];
    yellow_to_blue_ratio_proxy: number;
    roi_note: string;
  };
  disclaimer: string;
}


export interface ShapContributionItem {
  feature: string;
  value: number | string | null;
  shap_value: number;
  abs_shap: number;
  direction: 'positive' | 'negative' | string;
  rank: number;
}

export interface V1ExplainResponse {
  project: string;
  predicted_class: 1 | 2;
  class_label: string;
  class_1_probability: number;
  base_value: number;
  reconstructed_probability: number;
  additivity_error: number;
  feature_names: string[];
  shap_values: Record<string, number>;
  feature_contributions: ShapContributionItem[];
  positive_contributions: ShapContributionItem[];
  negative_contributions: ShapContributionItem[];
  explanation_metadata: {
    explainer_method: string;
    target_class_explained: number;
    target_class_label: string;
    model_version: string;
    background_samples: number;
    transformed_feature_names: string[];
  };
  disclaimer: string;
}


export interface GlobalShapFeatureItem {
  feature: string;
  mean_abs_shap: number;
  mean_signed_shap: number;
  rank: number;
}

export interface V1GlobalExplainResponse {
  explainer_method: string;
  background_samples: number;
  evaluated_samples: number;
  base_value: number;
  max_additivity_error: number;
  global_feature_importance: GlobalShapFeatureItem[];
  transformed_feature_names: string[];
  disclaimer: string;
}


export interface ModelComparisonMetricRow {
  model_key: string;
  model_name: string;
  cv_roc_auc_mean: number;
  test_accuracy: number;
  test_precision: number;
  test_recall: number;
  test_f1: number;
  test_roc_auc: number;
  test_pr_auc: number;
  TP: number;
  TN: number;
  FP: number;
  FN: number;
}

export interface PaperDiscrepancyAudit {
  stated_confusion_matrix: {
    TP: number;
    TN: number;
    FP: number;
    FN: number;
    total: number;
  };
  paper_reported_metrics: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
  };
  calculated_from_confusion_matrix: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
  };
  discrepancy_detected: boolean;
  note: string;
}

export interface ModelMetricsResponse {
  project: string;
  model_version: string;
  dataset: string;
  feature_columns: string[];
  class_mapping: Record<string, string>;
  ensemble_weights: Record<string, number>;
  cv_metrics_ensemble: Record<string, { mean: number; std: number }>;
  test_comparison: ModelComparisonMetricRow[];
  paper_discrepancy_audit: PaperDiscrepancyAudit | null;
}

export interface ResearchAssessmentRecord {
  payload: PatientDataPayload;
  modelKey: ModelKey;
  legacyResponse?: PredictionApiResponse;
  v1Response: V1PredictionResponse;
  shapResponse: V1ExplainResponse | null;
  shapErrorMessage: string | null;
  submittedAtIso: string;
}

// ==========================================
// Module C — WHO Global Mortality Analytics
// ==========================================

export interface AnalyticsDatasetInfo {
  key: string;
  indicator_code: string;
  title: string;
  unit: string;
  clean_rows: number;
  missing_numeric_values: number;
  years: number[];
  countries: number | null;
}

export interface AnalyticsOverviewResponse {
  source: string;
  api_base_url: string;
  license_and_terms: string;
  processed_at_utc: string;
  datasets: AnalyticsDatasetInfo[];
  total_cirrhosis_countries_2019: number;
  cirrhosis_global_mean_both_sexes_all_ages_2019: number;
  highest_cirrhosis_country_2019: {
    country_code: string;
    country_name: string;
    region: string;
    rate_per_100k: number;
  };
  lowest_cirrhosis_country_2019: {
    country_code: string;
    country_name: string;
    region: string;
    rate_per_100k: number;
  };
  latest_global_hepatitis_rate_per_100k: {
    year: number;
    rate_per_100k: number;
  };
  total_hbv_deaths_2022_across_reporting_countries: number;
  unavailable_indicators: string[];
  disclaimer: string;
}


export interface CountryCirrhosisRecord {
  country_code: string;
  country_name: string;
  region: string;
  year: number;
  sex: string;
  age_group: string;
  cirrhosis_rate_per_100k: number;
  hbv_deaths_2022: number | null;
}

export interface CountryAnalyticsResponse {
  indicator_code: string;
  indicator_title: string;
  unit: string;
  source: string;
  total_matching: number;
  available_regions: string[];
  records: CountryCirrhosisRecord[];
}

export interface TrendPoint {
  spatial_type: string;
  spatial_code: string;
  spatial_name: string;
  year: number;
  rate_per_100k: number;
  sex: string | null;
  data_nature: string | null;
}

export interface MortalityTrendsResponse {
  indicator_code: string;
  indicator_title: string;
  unit: string;
  source: string;
  year_range: number[];
  available_spatial_codes: Array<{
    spatial_type: string;
    spatial_code: string;
    spatial_name: string;
  }>;
  series: TrendPoint[];
}

export interface AgeGroupAggregate {
  age_group: string;
  region: string;
  country_count: number;
  mean_rate_per_100k: number;
  median_rate_per_100k: number;
  min_rate_per_100k: number;
  max_rate_per_100k: number;
}

export interface AgeGroupsResponse {
  indicator_code: string;
  indicator_title: string;
  unit: string;
  year: number;
  sex_filter: string;
  source: string;
  groups: AgeGroupAggregate[];
  unavailable_note: string;
}

export interface GenderAggregate {
  sex: string;
  region: string;
  country_count: number;
  mean_rate_per_100k: number;
  median_rate_per_100k: number;
  min_rate_per_100k: number;
  max_rate_per_100k: number;
}

export interface GenderAnalyticsResponse {
  indicator_code: string;
  indicator_title: string;
  unit: string;
  year: number;
  age_group_filter: string;
  source: string;
  groups: GenderAggregate[];
}

export interface CountryComparisonRow {
  country_code: string;
  country_name: string;
  region: string;
  cirrhosis_rate_both_sexes_2019_per_100k: number | null;
  cirrhosis_rate_male_2019_per_100k: number | null;
  cirrhosis_rate_female_2019_per_100k: number | null;
  hbv_deaths_2022_count: number | null;
  latest_hepatitis_rate_per_100k: number | null;
  latest_hepatitis_year: number | null;
}

export interface CountryComparisonResponse {
  source: string;
  cirrhosis_indicator: string;
  hbv_indicator: string;
  hepatitis_trend_indicator: string;
  age_group_filter: string;
  requested_countries: string[];
  missing_countries: string[];
  countries: CountryComparisonRow[];
}

export interface AssistantStatusResponse {
  llm_configured: boolean;
  provider: string;
  supported_topics: string[];
  disclaimer: string;
}

export interface AssistantChatResponse {
  reply: string;
  mode: string;
  llm_configured: boolean;
  provider: string;
  safety_refusal: boolean;
  matched_topics: string[];
  disclaimer: string;
}

export interface AdminOverviewResponse {
  admin_email: string;
  database_connected: boolean;
  table_counts: Record<string, number>;
  monitoring: ModelStatusResponse;
  recent_audit_logs: Array<{
    id: number;
    event_type: string;
    resource: string;
    status_code: number;
    detail: string;
    created_at: string;
  }>;
}
