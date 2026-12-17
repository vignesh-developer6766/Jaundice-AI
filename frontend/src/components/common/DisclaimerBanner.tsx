import { AlertTriangle } from 'lucide-react';
import { SCIENTIFIC_DISCLAIMER } from '../../constants/ilpd';
import styles from './DisclaimerBanner.module.css';

interface DisclaimerBannerProps {
  compact?: boolean;
}

export function DisclaimerBanner({ compact = false }: DisclaimerBannerProps) {
  return (
    <aside
      aria-label="Scientific and medical disclaimer"
      className={`${styles.banner} ${compact ? styles.compact : ''}`}
    >
      <span className={styles.iconWrap} aria-hidden="true">
        <AlertTriangle size={20} strokeWidth={2} />
      </span>
      <div className={styles.content}>
        <p className={styles.title}>Experimental Research Notice</p>
        <p className={styles.text}>{SCIENTIFIC_DISCLAIMER}</p>
      </div>
    </aside>
  );
}
