import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Bot, BookOpen, Send, ShieldAlert, Trash2 } from 'lucide-react';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import { PageHeader } from '../components/common/PageHeader';
import { StatusAlert } from '../components/common/StatusAlert';
import { ILPD_FEATURES } from '../constants/ilpd';
import { useAssessment } from '../context/useAssessment';
import type { ApiClientError } from '../services/api';
import { fetchAssistantStatus, sendAssistantMessage } from '../services/assistantApi';
import { isApiConfigured } from '../services/predictionApi';
import type { AssistantStatusResponse } from '../types/research';
import styles from './ResearchPages.module.css';

interface ChatTurn {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  mode?: string;
  safetyRefusal?: boolean;
}

const STARTER_PROMPTS = [
  'What is Direct Bilirubin (DB) vs Total Bilirubin (TB)?',
  'Explain SGPT (ALT) and SGOT (AST) markers',
  'What does ILPD Selector 1 vs Selector 2 mean?',
  'How do SHAP values explain the ensemble output?',
];

function renderFormattedAssistantText(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((segment, index) => {
    if (segment.startsWith('**') && segment.endsWith('**') && segment.length > 4) {
      return <strong key={index}>{segment.slice(2, -2)}</strong>;
    }
    return <span key={index}>{segment}</span>;
  });
}

export function AiAssistantPage() {
  const { latestResearchAssessment } = useAssessment();
  const [status, setStatus] = useState<AssistantStatusResponse | null>(null);
  const [messageInput, setMessageInput] = useState('');
  const [includeSession, setIncludeSession] = useState(false);
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);

  useEffect(() => {
    if (!isApiConfigured()) return;
    const controller = new AbortController();
    fetchAssistantStatus(controller.signal)
      .then((res) => setStatus(res))
      .catch(() => setStatus(null));
    return () => controller.abort();
  }, []);

  const submitQuestion = async (rawText: string) => {
    const trimmed = rawText.trim();
    if (trimmed.length < 2) return;
    setSending(true);
    setErrorMsg(null);
    const userTurn: ChatTurn = {
      id: `u-${Date.now()}`,
      sender: 'user',
      text: trimmed,
    };
    setTurns((prev) => [...prev, userTurn]);
    setMessageInput('');

    const sessionSummary =
      includeSession && latestResearchAssessment
        ? `Model ${latestResearchAssessment.v1Response.model_key}, ${latestResearchAssessment.v1Response.class_label}, estimated probability ${(latestResearchAssessment.v1Response.class_1_probability * 100).toFixed(1)}%`
        : null;

    try {
      const res = await sendAssistantMessage({
        message: trimmed,
        include_session_context: includeSession && Boolean(sessionSummary),
        session_summary: sessionSummary,
      });
      setTurns((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          sender: 'assistant',
          text: res.reply,
          mode: res.mode,
          safetyRefusal: res.safety_refusal,
        },
      ]);
    } catch (err) {
      const apiErr = err as ApiClientError;
      setErrorMsg(apiErr.message ?? 'Assistant request failed.');
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    void submitQuestion(messageInput);
  };

  return (
    <div className={styles.page}>
      <PageHeader
        eyebrow="Module 9 — Educational Clinical Terminology"
        title="AI Health Information Assistant"
        subtitle="Backend-guarded educational explanations of liver function biomarkers (TB, DB, ALP, ALT, AST, TP, ALB, A/G Ratio) and ML/SHAP outputs."
        actions={
          turns.length > 0 ? (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setTurns([])}
            >
              <Trash2 size={16} aria-hidden="true" />
              Clear Chat
            </button>
          ) : null
        }
      />

      <DisclaimerBanner compact />

      <StatusAlert
        variant="info"
        title={
          status?.llm_configured
            ? `Configured Backend Provider: ${status.provider}`
            : 'Verified Educational Glossary Mode (No External LLM Key Configured)'
        }
      >
        <p>
          Questions run strictly through FastAPI with prompt safety guardrails and rate limiting.
          Diagnosis confirmations, prescriptions, or dosage recommendations are automatically refused.
        </p>
      </StatusAlert>

      <section className="card" aria-labelledby="assistant-chat-heading">
        <h2
          id="assistant-chat-heading"
          style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
        >
          <Bot size={20} color="var(--color-teal-primary)" aria-hidden="true" />
          Ask an Educational Question
        </h2>

        <div className={styles.chipRow} style={{ marginBottom: '0.85rem' }}>
          {STARTER_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              className={styles.chipButton}
              disabled={sending}
              onClick={() => void submitQuestion(q)}
            >
              {q}
            </button>
          ))}
        </div>

        {errorMsg ? (
          <StatusAlert variant="error" title="Assistant Request Error">
            <p>{errorMsg}</p>
          </StatusAlert>
        ) : null}

        {turns.length > 0 ? (
          <div
            style={{
              display: 'grid',
              gap: '0.65rem',
              marginBottom: '0.9rem',
              maxBlockSize: '22rem',
              overflowY: 'auto',
              padding: '0.75rem',
              borderRadius: 'var(--radius-md)',
              backgroundColor: 'var(--color-bg-page)',
              border: '1px solid var(--color-border-soft)',
            }}
            role="log"
            aria-label="Assistant conversation transcript"
          >
            {turns.map((turn) => (
              <div
                key={turn.id}
                style={{
                  padding: '0.65rem 0.85rem',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor:
                    turn.sender === 'user'
                      ? 'var(--color-bg-teal-tint)'
                      : turn.safetyRefusal
                        ? 'var(--color-warning-bg)'
                        : 'var(--color-bg-surface)',
                  border: '1px solid var(--color-border-soft)',
                }}
              >
                <div
                  style={{
                    fontSize: '0.75rem',
                    fontWeight: 700,
                    color: 'var(--color-navy-heading)',
                    marginBottom: '0.2rem',
                  }}
                >
                  {turn.sender === 'user'
                    ? 'You'
                    : `Jaundice AI Assistant (${turn.mode ?? 'glossary'})`}
                </div>
                <p style={{ whiteSpace: 'pre-wrap', fontSize: '0.9rem' }}>
                  {turn.sender === 'assistant'
                    ? renderFormattedAssistantText(turn.text)
                    : turn.text}
                </p>
              </div>
            ))}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className={styles.section}>
          <div className={styles.filterField}>
            <label htmlFor="assistant-question" className={styles.filterLabel}>
              Your Question (avoid entering personal patient names)
            </label>
            <input
              id="assistant-question"
              type="text"
              minLength={2}
              maxLength={800}
              required
              className={styles.controlInput}
              placeholder="e.g. What is Direct Bilirubin and how is it used in ILPD?"
              value={messageInput}
              onChange={(e) => setMessageInput(e.target.value)}
            />
          </div>

          {latestResearchAssessment ? (
            <label
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.5rem',
                fontSize: '0.875rem',
                color: 'var(--color-text-secondary)',
              }}
            >
              <input
                type="checkbox"
                checked={includeSession}
                onChange={(e) => setIncludeSession(e.target.checked)}
              />
              Include non-PII summary of active session prediction (optional)
            </label>
          ) : null}

          <div>
            <button type="submit" className="btn btn-primary" disabled={sending}>
              <Send size={17} aria-hidden="true" />
              {sending ? 'Answering...' : 'Ask Educational Assistant'}
            </button>
          </div>
        </form>
      </section>

      <section className="card" aria-labelledby="biomarker-glossary-heading">
        <h2
          id="biomarker-glossary-heading"
          style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}
        >
          <BookOpen size={20} color="var(--color-teal-primary)" aria-hidden="true" />
          Verified ILPD Biomarker Reference Glossary (No Unverified Lab Cutoffs)
        </h2>
        <div
          tabIndex={0}
          role="region"
          aria-labelledby="glossary-table-caption"
          className="table-wrapper"
        >
          <table className="data-table">
            <caption id="glossary-table-caption">
              Educational description of all 10 parameters accepted by Jaundice AI
            </caption>
            <thead>
              <tr>
                <th scope="col">Parameter</th>
                <th scope="col">Dataset Column</th>
                <th scope="col">Unit</th>
                <th scope="col">Description</th>
              </tr>
            </thead>
            <tbody>
              {ILPD_FEATURES.map((feat) => (
                <tr key={feat.formKey}>
                  <th scope="row">{feat.label}</th>
                  <td>
                    <code>{feat.datasetColumn}</code>
                  </td>
                  <td>{feat.unit}</td>
                  <td>{feat.helperText}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <StatusAlert variant="info" title="Safety Guardrails">
        <p>
          <ShieldAlert size={16} style={{ verticalAlign: 'text-bottom', marginRight: '0.35rem' }} aria-hidden="true" />
          Neither the ML pipeline nor the AI Assistant replaces physician interpretation or
          laboratory reference intervals from your testing facility.
        </p>
      </StatusAlert>
    </div>
  );
}
