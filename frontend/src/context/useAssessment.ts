import { createContext, useContext } from 'react';
import type { Dispatch, SetStateAction } from 'react';
import type { BackendHealthStatus } from '../services/predictionApi';
import type { AssessmentRecord, PatientFormValues } from '../types/assessment';
import type {
  AuthUser,
  ModelKey,
  ResearchAssessmentRecord,
  V1HealthResponse,
} from '../types/research';

export interface AssessmentContextValue {
  formValues: PatientFormValues;
  setFormValues: Dispatch<SetStateAction<PatientFormValues>>;
  selectedModelKey: ModelKey;
  setSelectedModelKey: (key: ModelKey) => void;
  latestAssessment: AssessmentRecord | null;
  setLatestAssessment: (record: AssessmentRecord | null) => void;
  latestResearchAssessment: ResearchAssessmentRecord | null;
  setLatestResearchAssessment: (record: ResearchAssessmentRecord | null) => void;
  sessionPredictionsCount: number;
  clearAllAssessmentData: () => void;
  backendHealth: BackendHealthStatus;
  v1Health: V1HealthResponse | null;
  isCheckingHealth: boolean;
  refreshHealth: () => Promise<void>;
  authToken: string | null;
  authUser: AuthUser | null;
  setAuthSession: (token: string, user: AuthUser) => void;
  clearAuthSession: () => void;
}

export const AssessmentContext = createContext<AssessmentContextValue | null>(null);

export function useAssessment(): AssessmentContextValue {
  const ctx = useContext(AssessmentContext);
  if (!ctx) {
    throw new Error('useAssessment must be used within an AssessmentProvider');
  }
  return ctx;
}
