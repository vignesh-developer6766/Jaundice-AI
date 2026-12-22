import styles from './ChartShared.module.css';

export interface HorizontalBarDatum {
  label: string;
  value: number;
  sublabel?: string;
  accent?: 'teal' | 'navy' | 'amber' | 'coral';
}

interface HorizontalBarChartProps {
  title: string;
  caption: string;
  unitLabel?: string;
  items: HorizontalBarDatum[];
  maxOverride?: number;
  decimals?: number;
}

const ACCENT_CLASS: Record<NonNullable<HorizontalBarDatum['accent']>, string> = {
  teal: styles.barTeal,
  navy: styles.barNavy,
  amber: styles.barAmber,
  coral: styles.barCoral,
};

export function HorizontalBarChart({
  title,
  caption,
  unitLabel = '',
  items,
  maxOverride,
  decimals = 2,
}: HorizontalBarChartProps) {
  if (items.length === 0) {
    return (
      <div className={styles.emptyChart} role="status">
        No data available to plot for {title}.
      </div>
    );
  }

  const maxVal =
    maxOverride ?? Math.max(...items.map((item) => item.value), 0.0001);

  return (
    <figure className={styles.figure}>
      <figcaption className={styles.figcaption}>
        <strong className={styles.figureTitle}>{title}</strong>
        <span className={styles.figureCaption}>{caption}</span>
      </figcaption>

      <div className={styles.barList} role="list" aria-label={title}>
        {items.map((item) => {
          const pct = Math.max(0, Math.min(100, (item.value / maxVal) * 100));
          const accent = ACCENT_CLASS[item.accent ?? 'teal'];
          return (
            <div key={item.label} className={styles.barRow} role="listitem">
              <div className={styles.barLabelCol}>
                <span className={styles.barLabel}>{item.label}</span>
                {item.sublabel ? (
                  <span className={styles.barSublabel}>{item.sublabel}</span>
                ) : null}
              </div>

              <div className={styles.barTrack} aria-hidden="true">
                <div
                  className={`${styles.barFill} ${accent}`}
                  style={{ width: `${pct.toFixed(1)}%` }}
                />
              </div>

              <span className={styles.barValue}>
                {item.value.toFixed(decimals)}
                {unitLabel ? ` ${unitLabel}` : ''}
              </span>
            </div>
          );
        })}
      </div>
    </figure>
  );
}
