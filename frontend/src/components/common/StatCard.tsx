import type { ReactNode } from 'react';
import styles from './StatCard.module.css';

interface StatCardProps {
  label: string;
  value: string;
  detail: string;
  icon: ReactNode;
}

export function StatCard({ label, value, detail, icon }: StatCardProps) {
  return (
    <article className={`card ${styles.statCard}`}>
      <div className={styles.topRow}>
        <span className={styles.label}>{label}</span>
        <span className={styles.iconBox} aria-hidden="true">
          {icon}
        </span>
      </div>
      <p className={styles.value}>{value}</p>
      <p className={styles.detail}>{detail}</p>
    </article>
  );
}
