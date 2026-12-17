import { useEffect } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import { NAV_ROUTES } from './constants/navigation';
import { AssessmentPage } from './pages/AssessmentPage';
import { DashboardPage } from './pages/DashboardPage';
import { DatasetPage } from './pages/DatasetPage';
import { DisclaimerPage } from './pages/DisclaimerPage';
import { HomePage } from './pages/HomePage';
import { ModelPage } from './pages/ModelPage';
import { ResultsPage } from './pages/ResultsPage';

export default function App() {
  const location = useLocation();

  useEffect(() => {
    const matched = NAV_ROUTES.find((route) => route.path === location.pathname);
    document.title = matched ? matched.pageTitle : 'Jaundice AI | Experimental ILPD Research';
  }, [location.pathname]);

  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/assessment" element={<AssessmentPage />} />
        <Route path="/results" element={<ResultsPage />} />
        <Route path="/model" element={<ModelPage />} />
        <Route path="/dataset" element={<DatasetPage />} />
        <Route path="/disclaimer" element={<DisclaimerPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  );
}
