import { useCallback, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { INITIAL_FORM_VALUES } from '../constants/ilpd';
import { checkBackendHealth, isApiConfigured } from '../services/predictionApi';
import type { BackendHealthStatus } from '../services/predictionApi';
import { checkV1Health } from '../services/researchApi';
import type { AssessmentRecord, PatientFormValues } from '../types/assessment';
import type {
  AuthUser,
  ModelKey,
  ResearchAssessmentRecord,
  V1HealthResponse,
} from '../types/research';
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
 * Stores active form inputs, prediction outputs, and optional JWT auth token strictly
 * in React memory (never persisted to localStorage, sessionStorage, or cookies).
 */
export function AssessmentProvider({ children }: { children: ReactNode }) {
  const [formValues, setFormValues] = useState<PatientFormValues>(INITIAL_FORM_VALUES);
  const [selectedModelKey, setSelectedModelKey] = useState<ModelKey>('hybrid_ensemble');
  const [latestAssessment, setLatestAssessment] = useState<AssessmentRecord | null>(null);
  const [latestResearchAssessment, setLatestResearchAssessment] =
    useState<ResearchAssessmentRecord | null>(null);
  const [sessionPredictionsCount, setSessionPredictionsCount] = useState<number>(0);
  const [backendHealth, setBackendHealth] =
    useState<BackendHealthStatus>(INITIAL_HEALTH_STATUS);
  const [v1Health, setV1Health] = useState<V1HealthResponse | null>(null);
  const [isCheckingHealth, setIsCheckingHealth] = useState<boolean>(isApiConfigured());
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);

  const runHealthChecks = useCallback(async (signal?: AbortSignal) => {
    const [legacyStatus, unifiedStatus] = await Promise.all([
      checkBackendHealth(signal),
      checkV1Health(signal).catch(() => null),
    ]);
    return { legacyStatus, unifiedStatus };
  }, []);

  const refreshHealth = useCallback(async () => {
    setIsCheckingHealth(true);
    try {
      const { legacyStatus, unifiedStatus } = await runHealthChecks();
      setBackendHealth(legacyStatus);
      setV1Health(unifiedStatus);
    } finally {
      setIsCheckingHealth(false);
    }
  }, [runHealthChecks]);

  useEffect(() => {
    if (!isApiConfigured()) {
      return;
    }

    const controller = new AbortController();
    runHealthChecks(controller.signal)
      .then(({ legacyStatus, unifiedStatus }) => {
        setBackendHealth(legacyStatus);
        setV1Health(unifiedStatus);
        if (unifiedStatus?.selected_model_key) {
          setSelectedModelKey(unifiedStatus.selected_model_key);
        }
        setIsCheckingHealth(false);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return;
        }
        setIsCheckingHealth(false);
      });

    return () => controller.abort();
  }, [runHealthChecks]);

  const handleSetLatestResearchAssessment = useCallback(
    (record: ResearchAssessmentRecord | null) => {
      setLatestResearchAssessment(record);
      if (record) {
        setSessionPredictionsCount((c) => c + 1);
      }
    },
    []
  );

  const clearAllAssessmentData = useCallback(() => {
    setFormValues(INITIAL_FORM_VALUES);
    setLatestAssessment(null);
    setLatestResearchAssessment(null);
  }, []);

  const setAuthSession = useCallback((token: string, user: AuthUser) => {
    setAuthToken(token);
    setAuthUser(user);
  }, []);

  const clearAuthSession = useCallback(() => {
    setAuthToken(null);
    setAuthUser(null);
  }, []);

  return (
    <AssessmentContext.Provider
      value={{
        formValues,
        setFormValues,
        selectedModelKey,
        setSelectedModelKey,
        latestAssessment,
        setLatestAssessment,
        latestResearchAssessment,
        setLatestResearchAssessment: handleSetLatestResearchAssessment,
        sessionPredictionsCount,
        clearAllAssessmentData,
        backendHealth,
        v1Health,
        isCheckingHealth,
        refreshHealth,
        authToken,
        authUser,
        setAuthSession,
        clearAuthSession,
      }}
    >
      {children}
    </AssessmentContext.Provider>
  );
}
