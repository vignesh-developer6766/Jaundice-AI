import { useEffect } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { ALL_SEARCHABLE_ROUTES } from './constants/navigation';
import { ClinicalLayout } from './layouts/ClinicalLayout';
import { AboutPage } from './pages/AboutPage';
import { AiAssistantPage } from './pages/AiAssistantPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { AssessmentPage } from './pages/AssessmentPage';
import { CountryComparisonPage } from './pages/CountryComparisonPage';
import { DashboardPage } from './pages/DashboardPage';
import { DatasetPage } from './pages/DatasetPage';
import { DisclaimerPage } from './pages/DisclaimerPage';
import { ExplainableAiPage } from './pages/ExplainableAiPage';
import { EyeAnalysisPage } from './pages/EyeAnalysisPage';
import { HomePage } from './pages/HomePage';
import { MedicalReportsPage } from './pages/MedicalReportsPage';
import { ModelPage } from './pages/ModelPage';
import { PatientHistoryPage } from './pages/PatientHistoryPage';
import { ResultsPage } from './pages/ResultsPage';
import { SettingsPage } from './pages/SettingsPage';

export default function App() {
  const location = useLocation();

  useEffect(() => {
    const matched = ALL_SEARCHABLE_ROUTES.find((route) => route.path === location.pathname);
    document.title = matched ? matched.pageTitle : 'Jaundice AI | Clinical Intelligence Platform';
  }, [location.pathname]);

  return (
    <ClinicalLayout>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/assessment" element={<AssessmentPage />} />
        <Route path="/results" element={<ResultsPage />} />
        <Route path="/explainability" element={<ExplainableAiPage />} />
        <Route path="/eye-analysis" element={<EyeAnalysisPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/country-comparison" element={<CountryComparisonPage />} />
        <Route path="/history" element={<PatientHistoryPage />} />
        <Route path="/reports" element={<MedicalReportsPage />} />
        <Route path="/assistant" element={<AiAssistantPage />} />
        <Route path="/model" element={<ModelPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/dataset" element={<DatasetPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/disclaimer" element={<DisclaimerPage />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </ClinicalLayout>
  );
}
