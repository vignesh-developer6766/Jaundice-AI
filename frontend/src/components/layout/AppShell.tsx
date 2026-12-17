import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  ClipboardPlus,
  Cpu,
  Database,
  FileCheck2,
  Home,
  LayoutDashboard,
  Menu,
  ShieldAlert,
  X,
} from 'lucide-react';
import { NAV_ROUTES } from '../../constants/navigation';
import { SCIENTIFIC_DISCLAIMER } from '../../constants/ilpd';
import { useAssessment } from '../../context/useAssessment';
import { getApiBaseUrlLabel } from '../../services/predictionApi';
import styles from './AppShell.module.css';

const ROUTE_ICONS: Record<string, ReactNode> = {
  '/': <Home size={18} strokeWidth={2} />,
  '/dashboard': <LayoutDashboard size={18} strokeWidth={2} />,
  '/assessment': <ClipboardPlus size={18} strokeWidth={2} />,
  '/results': <FileCheck2 size={18} strokeWidth={2} />,
  '/model': <Cpu size={18} strokeWidth={2} />,
  '/dataset': <Database size={18} strokeWidth={2} />,
  '/disclaimer': <ShieldAlert size={18} strokeWidth={2} />,
};

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { backendHealth, isCheckingHealth } = useAssessment();

  useEffect(() => {
    if (!mobileMenuOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileMenuOpen]);

  const statusTitle = isCheckingHealth
    ? 'Checking API...'
    : backendHealth.state === 'healthy'
      ? 'API & Model Ready'
      : backendHealth.state === 'model-unavailable'
        ? 'Model Unavailable'
        : backendHealth.state === 'unreachable' || backendHealth.state === 'error'
          ? 'Backend Unreachable'
          : 'API URL Not Set';

  const dotClass =
    backendHealth.state === 'healthy'
      ? styles.statusDotReady
      : backendHealth.state === 'model-unavailable' ||
          backendHealth.state === 'unreachable' ||
          backendHealth.state === 'error'
        ? styles.statusDotError
        : styles.statusDotPending;

  return (
    <div className={styles.shell}>
      <a href="#page-title" className="skip-link">
        Skip to main content
      </a>

      {/* Mobile & Tablet Top Bar */}
      <header className={styles.mobileHeader}>
        <NavLink
          to="/"
          className={styles.brandLink}
          onClick={() => setMobileMenuOpen(false)}
        >
          <span className={styles.brandMark} aria-hidden="true">
            <Activity size={20} strokeWidth={2.25} />
          </span>
          <span className={styles.brandText}>
            <span className={styles.brandTitle}>Jaundice AI</span>
            <span className={styles.brandSub}>ILPD Research</span>
          </span>
        </NavLink>

        <button
          type="button"
          className={styles.menuButton}
          aria-expanded={mobileMenuOpen}
          aria-controls="primary-navigation"
          aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setMobileMenuOpen((prev) => !prev)}
        >
          {mobileMenuOpen ? <X size={20} aria-hidden="true" /> : <Menu size={20} aria-hidden="true" />}
          <span>{mobileMenuOpen ? 'Close' : 'Menu'}</span>
        </button>
      </header>

      {/* Sidebar (Persistent on desktop, toggleable drawer on mobile/tablet) */}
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
              <Activity size={22} strokeWidth={2.25} />
            </span>
            <span className={styles.brandText}>
              <span className={styles.brandTitle}>Jaundice AI</span>
              <span className={styles.brandSub}>ILPD Research Suite</span>
            </span>
          </NavLink>
        </div>

        <nav
          id="primary-navigation"
          aria-label="Primary"
          className={styles.nav}
        >
          <ul className={styles.navList}>
            {NAV_ROUTES.map((item) => (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  end={item.path === '/'}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    `${styles.navLink} ${isActive ? styles.navLinkActive : ''}`
                  }
                >
                  <span className={styles.navIcon} aria-hidden="true">
                    {ROUTE_ICONS[item.path]}
                  </span>
                  <span className={styles.navTextWrap}>
                    <span className={styles.navLabel}>{item.label}</span>
                  </span>
                </NavLink>
              </li>
            ))}
          </ul>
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
            Zero storage: inputs remain in active memory only.
          </p>
        </div>
      </aside>

      {/* Main Content Area + Footer */}
      <div className={styles.contentColumn}>
        <main id="main-content" className={styles.main}>
          <div className={styles.container}>{children}</div>
        </main>

        <footer className={styles.footer}>
          <div className={styles.footerInner}>
            <p className={styles.footerTitle}>
              Jaundice AI — Experimental ILPD Liver Disease Classification Interface
            </p>
            <p className={styles.footerDisclaimer}>{SCIENTIFIC_DISCLAIMER}</p>
          </div>
        </footer>
      </div>
    </div>
  );
}
