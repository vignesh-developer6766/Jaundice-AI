import { useEffect, useMemo, useState } from 'react';
import type { FormEvent, ReactNode } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  ClipboardPlus,
  Cpu,
  Eye,
  FileCheck2,
  FileText,
  Globe2,
  History,
  LayoutDashboard,
  Menu,
  Search,
  Settings,
  UserCircle2,
  X,
} from 'lucide-react';
import { SCIENTIFIC_DISCLAIMER } from '../constants/ilpd';
import { ALL_SEARCHABLE_ROUTES, NAV_ROUTES } from '../constants/navigation';
import type { NavGroup } from '../constants/navigation';
import { useAssessment } from '../context/useAssessment';
import { getApiBaseUrlLabel } from '../services/predictionApi';
import styles from './ClinicalLayout.module.css';

const ROUTE_ICONS: Record<string, ReactNode> = {
  '/dashboard': <LayoutDashboard size={17} strokeWidth={2} />,
  '/assessment': <ClipboardPlus size={17} strokeWidth={2} />,
  '/results': <FileCheck2 size={17} strokeWidth={2} />,
  '/explainability': <BarChart3 size={17} strokeWidth={2} />,
  '/eye-analysis': <Eye size={17} strokeWidth={2} />,
  '/analytics': <Globe2 size={17} strokeWidth={2} />,
  '/history': <History size={17} strokeWidth={2} />,
  '/reports': <FileText size={17} strokeWidth={2} />,
  '/assistant': <Bot size={17} strokeWidth={2} />,
  '/model': <Cpu size={17} strokeWidth={2} />,
  '/settings': <Settings size={17} strokeWidth={2} />,
};

const NAV_GROUPS: readonly NavGroup[] = [
  'Clinical Core',
  'Diagnostics & Research',
  'Records & Reports',
  'System',
];

interface ClinicalLayoutProps {
  children: ReactNode;
}

export function ClinicalLayout({ children }: ClinicalLayoutProps) {
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchFocused, setSearchFocused] = useState(false);

  const { backendHealth, v1Health, isCheckingHealth, authUser } = useAssessment();

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMobileMenuOpen(false);
        setNotifOpen(false);
        setSearchFocused(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const searchMatches = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return [];
    return ALL_SEARCHABLE_ROUTES.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.shortDescription.toLowerCase().includes(q) ||
        (item.keywords ?? '').toLowerCase().includes(q)
    ).slice(0, 6);
  }, [searchQuery]);

  const allReady = v1Health?.status === 'Healthy' || backendHealth.state === 'healthy';
  const statusTitle = isCheckingHealth
    ? 'Checking API...'
    : allReady
      ? v1Health?.status === 'Healthy'
        ? 'API, Ensemble & WHO Ready'
        : 'API & Baseline Model Ready'
      : backendHealth.state === 'model-unavailable'
        ? 'Model Unavailable'
        : backendHealth.state === 'unreachable' || backendHealth.state === 'error'
          ? 'Backend Unreachable'
          : 'API URL Not Set';

  const dotClass = allReady
    ? styles.statusDotReady
    : backendHealth.state === 'model-unavailable' ||
        backendHealth.state === 'unreachable' ||
        backendHealth.state === 'error'
      ? styles.statusDotError
      : styles.statusDotPending;

  const handleSearchSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (searchMatches.length > 0) {
      navigate(searchMatches[0].path);
      setSearchQuery('');
      setSearchFocused(false);
    }
  };

  return (
    <div className={styles.shell}>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      {/* Left Scrollable Clinical Sidebar */}
      <aside
        className={`${styles.sidebar} ${mobileMenuOpen ? styles.sidebarOpen : ''}`}
      >
        <div className={styles.sidebarBrand}>
          <NavLink
            to="/"
            className={styles.brandLink}
            onClick={() => setMobileMenuOpen(false)}
          >
            <span className={styles.brandMark} aria-hidden="true">
              <Activity size={20} strokeWidth={2.3} />
            </span>
            <span className={styles.brandText}>
              <span className={styles.brandTitle}>JAUNDICE AI</span>
              <span className={styles.brandSub}>Clinical Intelligence</span>
            </span>
          </NavLink>
        </div>

        <nav
          id="primary-navigation"
          aria-label="Primary"
          className={styles.nav}
        >
          {NAV_GROUPS.map((groupName) => {
            const items = NAV_ROUTES.filter((item) => item.group === groupName);
            return (
              <div key={groupName} className={styles.navGroup}>
                <p className={styles.navGroupTitle}>{groupName}</p>
                <ul className={styles.navList}>
                  {items.map((item) => (
                    <li key={item.path}>
                      <NavLink
                        to={item.path}
                        onClick={() => setMobileMenuOpen(false)}
                        className={({ isActive }) =>
                          `${styles.navLink} ${isActive ? styles.navLinkActive : ''}`
                        }
                      >
                        <span className={styles.navIcon} aria-hidden="true">
                          {ROUTE_ICONS[item.path]}
                        </span>
                        <span className={styles.navLabel}>{item.label}</span>
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </nav>

        <div className={styles.sidebarFooter}>
          <div className={styles.envBadge}>
            <span className={`${styles.statusDot} ${dotClass}`} aria-hidden="true" />
            <div>
              <p className={styles.envTitle}>{statusTitle}</p>
              <p className={styles.envDetail} title={getApiBaseUrlLabel()}>
                {getApiBaseUrlLabel()}
              </p>
            </div>
          </div>
          <p className={styles.privacyTag}>
            Privacy: zero browser lab persistence by default.
          </p>
        </div>
      </aside>

      {/* Right Column: Sticky Top Navigation + Main Content + Disclaimer Footer */}
      <div className={styles.rightColumn}>
        <header className={styles.topBar} aria-label="Workspace utilities">
          <div className={styles.topBarLeft}>
            <button
              type="button"
              className={styles.menuButton}
              aria-expanded={mobileMenuOpen}
              aria-controls="primary-navigation"
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              onClick={() => setMobileMenuOpen((prev) => !prev)}
            >
              {mobileMenuOpen ? (
                <X size={18} aria-hidden="true" />
              ) : (
                <Menu size={18} aria-hidden="true" />
              )}
              <span>{mobileMenuOpen ? 'Close' : 'Menu'}</span>
            </button>

            <NavLink to="/" className={styles.mobileBrand}>
              <Activity size={18} aria-hidden="true" />
              <span>JAUNDICE AI</span>
            </NavLink>

            <form
              className={styles.searchWrap}
              role="search"
              onSubmit={handleSearchSubmit}
            >
              <label htmlFor="workspace-search" className="visually-hidden">
                Search platform modules and ILPD features
              </label>
              <Search size={16} className={styles.searchIcon} aria-hidden="true" />
              <input
                id="workspace-search"
                type="search"
                className={styles.searchInput}
                placeholder="Jump to module, biomarker, or WHO view..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => setSearchFocused(true)}
                onBlur={() => {
                  window.setTimeout(() => setSearchFocused(false), 160);
                }}
                autoComplete="off"
              />
              {searchFocused && searchMatches.length > 0 ? (
                <div className={styles.searchResults} role="region" aria-label="Search suggestions">
                  {searchMatches.map((match) => (
                    <button
                      key={match.path}
                      type="button"
                      className={styles.searchResultBtn}
                      onMouseDown={(e) => {
                        e.preventDefault();
                        navigate(match.path);
                        setSearchQuery('');
                        setSearchFocused(false);
                      }}
                    >
                      <span className={styles.searchResultTitle}>{match.label}</span>
                      <span className={styles.searchResultDesc}>{match.shortDescription}</span>
                    </button>
                  ))}
                </div>
              ) : null}
            </form>
          </div>

          <div className={styles.topBarRight}>
            <button
              type="button"
              className={styles.iconAction}
              aria-expanded={notifOpen}
              aria-label="System notifications"
              onClick={() => setNotifOpen((prev) => !prev)}
            >
              <Bell size={18} aria-hidden="true" />
              <span className={styles.notifDot} aria-hidden="true" />
            </button>

            <NavLink
              to={authUser ? '/settings' : '/history'}
              className={styles.profilePill}
              aria-label="Session profile and account"
            >
              <UserCircle2 size={18} aria-hidden="true" />
              <span className={styles.profileLabel}>
                {authUser ? `${authUser.full_name} (${authUser.role})` : 'Sign In / Guest'}
              </span>
            </NavLink>

            <NavLink
              to="/settings"
              className={styles.iconAction}
              aria-label="Platform settings"
            >
              <Settings size={18} aria-hidden="true" />
            </NavLink>

            {notifOpen ? (
              <div
                className={styles.notifPanel}
                role="region"
                aria-label="System notifications summary"
              >
                <p className={styles.notifTitle}>System Telemetry Notices</p>
                <ul className={styles.notifList}>
                  <li className={styles.notifItem}>
                    <strong>FastAPI &amp; ML Status</strong>
                    {statusTitle} ({getApiBaseUrlLabel()})
                  </li>
                  <li className={styles.notifItem}>
                    <strong>Research Boundary</strong>
                    Experimental ILPD &amp; WHO GHO platform — not a diagnostic tool.
                  </li>
                  <li className={styles.notifItem}>
                    <strong>Upcoming Persistence Modules</strong>
                    Patient History, PDF Reports, Sclera CV, and AI Assistant await Phases 3–11.
                  </li>
                </ul>
              </div>
            ) : null}
          </div>
        </header>

        <main id="main-content" className={styles.main}>
          <div className={styles.container}>{children}</div>
        </main>

        <footer className={styles.footer}>
          <div className={styles.footerInner}>
            <p className={styles.footerTitle}>
              JAUNDICE AI — Clinical Research &amp; Public-Health Analytics Platform
            </p>
            <p className={styles.footerDisclaimer}>{SCIENTIFIC_DISCLAIMER}</p>
          </div>
        </footer>
      </div>
    </div>
  );
}
