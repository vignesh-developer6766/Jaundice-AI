# Jaundice AI — Clinical SaaS UI/UX Design System (Phase 2)

> **Research & Accessibility Grounding:** Built from online healthcare SaaS / clinical telemetry UI best practices and **Modern Web Guidance** (`color`, `accessibility`, `responsive-table`, `navbar`). Never copies third-party branding, never uses fake patient metrics, and pairs color with icons/text at every state boundary (WCAG 1.4.1, 1.4.3 ≥ 4.5:1 text, 1.4.11 ≥ 3:1 UI borders/icons).

---

## 1. Research Takeaways & Design Decisions

1. **Scanning Over Reading Hierarchy:** Clinicians and researchers scan dashboards for immediate status signals before reading detail. Our persistent **Top Header** surfaces live API/Model readiness, session profile state, quick module search, notifications, and settings in one scan line.
2. **Progressive Disclosure & Zero Fake Telemetry:** Primary KPI cards surface exact dataset counts (`570` deduplicated ILPD rows, `180` WHO countries, `2.0.0-hybrid-research`), while dense SHAP contributions and 4-model test matrices sit cleanly inside structured scrollable `<table role="region">` tables and expandable drill-downs. Missing backend modules display honest empty/roadmap states instead of fabricated numbers.
3. **Quiet Clinical Canvas + Controlled Alert Saturation:** Off-white `#f4f7f9` page canvas paired with crisp `#ffffff` surfaces, deep medical navy `#0f2942` headings, primary clinical teal `#0f766e`, and soft mint `#e6f6f3` highlights. High-saturation crimson/amber hues are reserved exclusively for positive Selector-1 feature shifts, validation alerts, and safety disclaimers.
4. **Colorblind-Safe Data Visualization:** Multi-series charts in `TrendLineChart` and `HorizontalBarChart` adopt a colorblind-safe categorical palette inspired by **Okabe-Ito** (`#0f766e`, `#0072b2`, `#b45309`, `#b42318`, `#0284c7`, `#6b21a8`, `#15803d`), paired with `tabular-nums` alignment and semantic `<figure>`/`<figcaption>` + accessible data tables.

---

## 2. Design Tokens ([tokens.css](file:///d:/Jaundice-AI/frontend/src/styles/tokens.css))

| Token Group | Values | Purpose |
| :--- | :--- | :--- |
| **Canvas & Surfaces** | `--color-bg-page: #f3f6f9`, `--color-bg-surface: #ffffff`, `--color-bg-subtle: #eaf0f6`, `--color-bg-mint: #e6f6f3` | Calm, low-glare clinical background hierarchy |
| **Brand & Accent** | `--color-navy-heading: #0f2942`, `--color-teal-primary: #0f766e`, `--color-teal-strong: #115e59`, `--color-blue-accent: #0072b2` | Authoritative clinical hierarchy meeting ≥ 4.5:1 contrast |
| **Borders & Focus** | `--color-border-soft: #d6e0ea`, `--color-border-input: #64748b`, `--color-border-focus: #0f766e` | ≥ 3:1 input/control boundary contrast + `3px` `:focus-visible` outlines |
| **Semantic Status** | Success `#0f5132` on `#ecfdf3`, Warning `#7a4b00` on `#fffaeb`, Error `#b42318` on `#fef3f2` | Always paired with Lucide iconography & descriptive labels |
| **Numeric Typography** | `font-variant-numeric: tabular-nums` on KPIs, lab inputs, metrics, and table digits | Prevents visual jitter and aligns columns cleanly |

---

## 3. Navigation & Layout Architecture ([ClinicalLayout.tsx](file:///d:/Jaundice-AI/frontend/src/layouts/ClinicalLayout.tsx))

- **Scrollable Left Sidebar (`width: 16.75rem`, `overflow-y: auto`):** Organized into clinical workflow groups covering all **11 sections** (`Overview`, `Patient Assessment`, `AI Prediction`, `Explainable AI`, `Eye Image Analysis`, `Mortality Analytics`, `Patient History`, `Medical Reports`, `AI Health Assistant`, `Model Performance`, `Settings`), plus collapsible mobile drawer (`< 1024px`).
- **Top Navigation Bar (`height: 3.75rem`):** `JAUNDICE AI` header landmark with quick navigation/feature search, live system notifications popover (API, Ensemble, SHAP, WHO status & honest module notices), active session profile pill (`Research Guest`), and direct Settings link.
- **Preserved Legacy & Research Sub-Routes:** `/dashboard`, `/country-comparison`, `/dataset`, `/about`, and `/disclaimer` stay seamlessly reachable without breaking bookmarks.
