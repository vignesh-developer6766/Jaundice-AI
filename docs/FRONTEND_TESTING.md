# Frontend Testing Documentation

This guide covers automated validation/API tests and manual UI, accessibility, and responsiveness checks for `frontend/`.

---

## 1. Automated Commands

From `frontend/`:

```bash
# TypeScript typecheck + production bundle
npm run build

# Static linter (oxlint)
npm run lint

# Automated unit tests for ILPD validation & API error handling (Node test runner)
npm test

# React component & routing UI tests (Vitest + React Testing Library + jsdom)
npm run test:ui
```

---

## 2. Manual UI, Responsiveness & Accessibility Checklist

### A. Navigation & Pages
- [ ] All 7 routes load without console errors: `/`, `/dashboard`, `/assessment`, `/results`, `/model`, `/dataset`, `/disclaimer`.
- [ ] Unknown routes (e.g. `/nonexistent`) redirect cleanly to `/`.
- [ ] Browser `<title>` updates accurately on each route.
- [ ] Refreshing a sub-route (e.g. `/assessment`) on the deployed static host loads properly via SPA rewrite rule.

### B. Responsive Layouts
- [ ] **Desktop (`>= 1280px`)**: Persistent left sidebar, multi-column cards, no horizontal page overflow.
- [ ] **Tablet (`768px–1023px`)**: Sticky top bar with working `Menu` toggle button, 2-column form grid.
- [ ] **Mobile (`375px`)**: Single-column form inputs, `>= 48px` tap targets, readable wrapped tables without page clipping.

### C. Keyboard & Screen Reader Accessibility
- [ ] Pressing `Tab` from top reveals `"Skip to main content"` link and moves focus to `#page-title`.
- [ ] Every form input has a visible `<label>`, persistent unit badge, and `aria-describedby` helper text.
- [ ] Validation errors do **not** appear before touching/blurring a field or clicking submit.
- [ ] Submitting an empty/invalid form displays an error summary and moves focus to it.
- [ ] Visible `:focus-visible` ring appears on all links, buttons, radios, and inputs.
- [ ] Pressing `Escape` closes the mobile navigation drawer.

### D. Form Validation & API Error States
- [ ] Empty submission flags all 10 required fields.
- [ ] `age` rejects `0`, `121`, `-5`, `45.5`, and `"abc"`.
- [ ] Negative lab values (e.g., `TB: -0.2`) and non-numeric strings are blocked client-side.
- [ ] **Load Synthetic Sample** fills valid non-patient demo values and clears old errors.
- [ ] **Clear Form / Reset Inputs** empties all 10 fields and clears in-memory session results.
- [ ] Loading spinner displays and submit button disables during `POST /predict`.
- [ ] Backend unreachable / timeout shows a clear error banner with a **Retry Submission** button.
- [ ] HTTP `503` reports `"ML model is currently unavailable"` cleanly.
- [ ] Valid prediction navigates to `/results`, displays exact `Selector 1` or `Selector 2` classification + mandatory disclaimer, and never shows probabilities or SHAP values.

### E. Privacy Verification
- [ ] Browser DevTools → Application → `localStorage`, `sessionStorage`, `IndexedDB`, and Cookies contain **zero** patient inputs or prediction results.
- [ ] Reloading the page clears the active session form and results completely.
