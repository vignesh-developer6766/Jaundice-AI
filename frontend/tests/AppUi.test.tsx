import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../src/App';
import { ILPD_FEATURES } from '../src/constants/ilpd';
import { NAV_ROUTES } from '../src/constants/navigation';
import { AssessmentProvider } from '../src/context/AssessmentContext';

function renderAppAt(initialRoute: string) {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AssessmentProvider>
        <App />
      </AssessmentProvider>
    </MemoryRouter>
  );
}

describe('Jaundice AI UI Component & Routing Suite', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        new Response(JSON.stringify({ status: 'ok', model_loaded: true }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      )
    );
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('renders ClinicalLayout with all 11 primary navigation items and clinical disclaimer', () => {
    renderAppAt('/dashboard');

    expect(screen.getAllByText('JAUNDICE AI').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole('navigation', { name: 'Primary' })).toBeInTheDocument();
    expect(NAV_ROUTES).toHaveLength(11);
    for (const item of NAV_ROUTES) {
      expect(screen.getAllByRole('link', { name: item.label }).length).toBeGreaterThanOrEqual(1);
    }
    expect(
      screen.getAllByText(/For educational and research purposes only/i).length
    ).toBeGreaterThanOrEqual(1);
  });

  it('renders all 10 exact ILPD form controls and catches empty submission cleanly', () => {
    renderAppAt('/assessment');

    for (const feature of ILPD_FEATURES) {
      expect(
        screen.getAllByText(new RegExp(feature.datasetColumn.replace('/', '\\/'), 'i')).length
      ).toBeGreaterThanOrEqual(1);
    }

    const submitButton = screen.getByRole('button', { name: /Run Experimental Assessment/i });
    fireEvent.click(submitButton);
    expect(screen.getByRole('link', { name: 'Patient Age is required.' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'A/G Ratio is required.' })).toBeInTheDocument();
  });

  it('shows honest empty state on Results page before any session prediction', () => {
    renderAppAt('/results');
    expect(screen.getByRole('heading', { name: /No Assessment Result Yet/i })).toBeInTheDocument();
  });

  it('renders experimental sclera research warnings on Eye Image Analysis page', () => {
    renderAppAt('/eye-analysis');
    expect(screen.getByRole('heading', { name: /Eye Image \(Sclera\) Analysis/i })).toBeInTheDocument();
    expect(screen.getByText(/Quality & Sclera ROI Validation Only/i)).toBeInTheDocument();
  });

  it('renders AI Health Information Assistant safety disclaimer, starter prompts, and formatted glossary reply', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input) => {
        const url = String(input);
        if (url.includes('/api/v1/assistant/status')) {
          return new Response(
            JSON.stringify({
              llm_configured: false,
              provider: 'none',
              supported_topics: ['Total Bilirubin (TB)', 'Direct Bilirubin (DB)'],
              disclaimer: 'Educational only.',
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } }
          );
        }
        if (url.includes('/api/v1/assistant/chat')) {
          return new Response(
            JSON.stringify({
              reply: '**Total Bilirubin (TB):** Measures combined conjugated and unconjugated bilirubin.',
              mode: 'verified_glossary_fallback',
              llm_configured: false,
              provider: 'none',
              safety_refusal: false,
              matched_topics: ['Total Bilirubin (TB)'],
              disclaimer: 'Educational only.',
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } }
          );
        }
        return new Response(JSON.stringify({ status: 'ok', model_loaded: true }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      })
    );

    renderAppAt('/assistant');
    const starterBtn = screen.getByRole('button', {
      name: /What is Direct Bilirubin \(DB\) vs Total Bilirubin \(TB\)\?/i,
    });
    expect(screen.getByText(/Verified Educational Glossary Mode/i)).toBeInTheDocument();

    fireEvent.click(starterBtn);
    const strongLabel = await screen.findByText('Total Bilirubin (TB):');
    expect(strongLabel.tagName).toBe('STRONG');
    expect(screen.queryByText(/\*\*/)).not.toBeInTheDocument();
  });

  it('renders Settings, Monitoring & Admin telemetry card', async () => {
    renderAppAt('/settings');
    expect(
      screen.getByRole('heading', { name: /Live Model Monitoring & Runtime Status/i })
    ).toBeInTheDocument();
    expect(
      await screen.findByRole('button', { name: /Refresh Telemetry/i })
    ).toBeInTheDocument();
  });
});
