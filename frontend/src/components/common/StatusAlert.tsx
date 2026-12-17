import { AlertCircle, CheckCircle2, Info } from 'lucide-react';
import type { ReactNode } from 'react';
import styles from './StatusAlert.module.css';

interface StatusAlertProps {
  variant: 'error' | 'success' | 'info';
  title: string;
  children: ReactNode;
}

export function StatusAlert({ variant, title, children }: StatusAlertProps) {
  const Icon =
    variant === 'error' ? AlertCircle : variant === 'success' ? CheckCircle2 : Info;

  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={`${styles.alert} ${styles[variant]}`}
    >
      <span className={styles.icon} aria-hidden="true">
        <Icon size={20} strokeWidth={2} />
      </span>
      <div className={styles.body}>
        <p className={styles.title}>{title}</p>
        <div className={styles.message}>{children}</div>
      </div>
    </div>
  );
}
