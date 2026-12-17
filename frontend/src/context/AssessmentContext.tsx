import { useCallback, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { INITIAL_FORM_VALUES } from '../constants/ilpd';
import { checkBackendHealth, isApiConfigured } from '../services/predictionApi';
import type { BackendHealthStatus } from '../services/predictionApi';
import type { AssessmentRecord, PatientFormValues } from '../types/assessment';
import { AssessmentContext } from './useAssessment';

const INITIAL_HEALTH_STATUS: BackendHealthStatus = isApiConfigured()
  ? {
      state: 'idle',
      modelLoaded: false,
      message: 'Checking FastAPI backend status...',
    }
  : {
      state: 'not-configured',
      modelLoaded: false,
      message: 'Set VITE_API_BASE_URL (for example in frontend/.env) to connect to FastAPI.',
    };

/**
 * Stores form inputs, latest prediction, and live health state strictly in React memory.
 * Data is never persisted to localStorage, sessionStorage, cookies, or analytics.
 */
export function AssessmentProvider({ children }: { children: ReactNode }) {
  const [formValues, setFormValues] = useState<PatientFormValues>(INITIAL_FORM_VALUES);
  const [latestAssessment, setLatestAssessment] = useState<AssessmentRecord | null>(null);
  const [backendHealth, setBackendHealth] =
    useState<BackendHealthStatus>(INITIAL_HEALTH_STATUS);
  const [isCheckingHealth, setIsCheckingHealth] = useState<boolean>(isApiConfigured());

  const refreshHealth = useCallback(async () => {
    setIsCheckingHealth(true);
    try {
      const status = await checkBackendHealth();
      setBackendHealth(status);
    } finally {
      setIsCheckingHealth(false);
    }
  }, []);

  useEffect(() => {
    if (!isApiConfigured()) {
      return;
    }

    const controller = new AbortController();
    checkBackendHealth(controller.signal)
      .then((status) => {
        setBackendHealth(status);
        setIsCheckingHealth(false);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return;
        }
        setIsCheckingHealth(false);
      });

    return () => controller.abort();
  }, []);

  const clearAllAssessmentData = () => {
    setFormValues(INITIAL_FORM_VALUES);
    setLatestAssessment(null);
  };

  return (
    <AssessmentContext.Provider
      value={{
        formValues,
        setFormValues,
        latestAssessment,
        setLatestAssessment,
        clearAllAssessmentData,
        backendHealth,
        isCheckingHealth,
        refreshHealth,
      }}
    >
      {children}
    </AssessmentContext.Provider>
  );
}
