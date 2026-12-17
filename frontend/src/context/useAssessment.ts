import { createContext, useContext } from 'react';
import type { Dispatch, SetStateAction } from 'react';
import type { BackendHealthStatus } from '../services/predictionApi';
import type { AssessmentRecord, PatientFormValues } from '../types/assessment';

export interface AssessmentContextValue {
  formValues: PatientFormValues;
  setFormValues: Dispatch<SetStateAction<PatientFormValues>>;
  latestAssessment: AssessmentRecord | null;
  setLatestAssessment: (record: AssessmentRecord | null) => void;
  clearAllAssessmentData: () => void;
  backendHealth: BackendHealthStatus;
  isCheckingHealth: boolean;
  refreshHealth: () => Promise<void>;
}

export const AssessmentContext = createContext<AssessmentContextValue | null>(null);

export function useAssessment(): AssessmentContextValue {
  const ctx = useContext(AssessmentContext);
  if (!ctx) {
    throw new Error('useAssessment must be used within an AssessmentProvider');
  }
  return ctx;
}
