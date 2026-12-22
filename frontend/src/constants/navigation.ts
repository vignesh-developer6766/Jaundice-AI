export type NavGroup =
  | 'Clinical Core'
  | 'Diagnostics & Research'
  | 'Records & Reports'
  | 'System';

export interface NavRouteItem {
  path: string;
  label: string;
  group: NavGroup;
  shortDescription: string;
  pageTitle: string;
  keywords?: string;
}

/**
 * Primary 11 sidebar navigation routes matching the Clinical SaaS Dashboard architecture.
 */
export const NAV_ROUTES: readonly NavRouteItem[] = [
  {
    path: '/dashboard',
    label: 'Overview',
    group: 'Clinical Core',
    shortDescription: 'Research dashboard, model readiness & metrics',
    pageTitle: 'Overview | Jaundice AI',
    keywords: 'home dashboard overview summary status metrics',
  },
  {
    path: '/assessment',
    label: 'Patient Assessment',
    group: 'Clinical Core',
    shortDescription: 'Enter 10 ILPD liver function test values',
    pageTitle: 'Patient Assessment | Jaundice AI',
    keywords: 'lft bilirubin sgpt sgot alkphos albumin protein form input',
  },
  {
    path: '/results',
    label: 'AI Prediction',
    group: 'Clinical Core',
    shortDescription: 'Selector classification & probability output',
    pageTitle: 'AI Prediction | Jaundice AI',
    keywords: 'prediction selector probability risk classification output',
  },
  {
    path: '/explainability',
    label: 'Explainable AI',
    group: 'Diagnostics & Research',
    shortDescription: 'Global & patient-level SHAP feature drivers',
    pageTitle: 'Explainable AI | Jaundice AI',
    keywords: 'shap feature importance waterfall global local explain',
  },
  {
    path: '/eye-analysis',
    label: 'Eye Image Analysis',
    group: 'Diagnostics & Research',
    shortDescription: 'Experimental sclera computer-vision research',
    pageTitle: 'Eye Image Analysis | Jaundice AI',
    keywords: 'sclera eye image vision upload research experimental',
  },
  {
    path: '/analytics',
    label: 'Mortality Analytics',
    group: 'Diagnostics & Research',
    shortDescription: 'WHO GHO cirrhosis & hepatitis trends',
    pageTitle: 'Mortality Analytics | Jaundice AI',
    keywords: 'who global mortality cirrhosis hepatitis country comparison',
  },
  {
    path: '/history',
    label: 'Patient History',
    group: 'Records & Reports',
    shortDescription: 'Longitudinal LFT & prediction tracking',
    pageTitle: 'Patient History | Jaundice AI',
    keywords: 'patient profile longitudinal records database history',
  },
  {
    path: '/reports',
    label: 'Medical Reports',
    group: 'Records & Reports',
    shortDescription: 'Structured PDF research assessment reports',
    pageTitle: 'Medical Reports | Jaundice AI',
    keywords: 'pdf export report download summary',
  },
  {
    path: '/assistant',
    label: 'AI Health Assistant',
    group: 'Records & Reports',
    shortDescription: 'Educational liver marker & ML assistant',
    pageTitle: 'AI Health Assistant | Jaundice AI',
    keywords: 'assistant chat llm bilirubin glossary terminology education',
  },
  {
    path: '/model',
    label: 'Model Performance',
    group: 'System',
    shortDescription: '4-model benchmarks & paper audit',
    pageTitle: 'Model Performance | Jaundice AI',
    keywords: 'logistic regression random forest xgboost ensemble roc auc',
  },
  {
    path: '/settings',
    label: 'Settings',
    group: 'System',
    shortDescription: 'Environment diagnostics, dataset, privacy & admin',
    pageTitle: 'Settings | Jaundice AI',
    keywords: 'settings privacy disclaimer dataset about api config admin',
  },
] as const;

export const SECONDARY_ROUTES: readonly Omit<NavRouteItem, 'group'>[] = [
  {
    path: '/',
    label: 'Home Landing',
    shortDescription: 'Platform introduction & 3-module walkthrough',
    pageTitle: 'Jaundice AI | Clinical Intelligence Platform',
    keywords: 'landing start intro modules',
  },
  {
    path: '/country-comparison',
    label: 'Country Comparison',
    shortDescription: 'Compare WHO cirrhosis & HBV burden side-by-side',
    pageTitle: 'Country Comparison | Jaundice AI',
    keywords: 'country comparison ind usa chn bra egy iso3',
  },
  {
    path: '/dataset',
    label: 'Dataset Information',
    shortDescription: 'UCI ILPD & WHO GHO dataset provenance',
    pageTitle: 'Dataset Information | Jaundice AI',
    keywords: 'ilpd uci who gho preprocessing rows missing',
  },
  {
    path: '/about',
    label: 'About Research Study',
    shortDescription: 'Academic scope & severity/mortality boundaries',
    pageTitle: 'About | Jaundice AI',
    keywords: 'research paper scope future work limitations',
  },
  {
    path: '/disclaimer',
    label: 'Disclaimer & Privacy',
    shortDescription: 'Non-diagnostic boundaries & privacy controls',
    pageTitle: 'Disclaimer & Privacy | Jaundice AI',
    keywords: 'disclaimer privacy non-diagnostic legal ethics',
  },
] as const;

export const ALL_SEARCHABLE_ROUTES = [...NAV_ROUTES, ...SECONDARY_ROUTES];
