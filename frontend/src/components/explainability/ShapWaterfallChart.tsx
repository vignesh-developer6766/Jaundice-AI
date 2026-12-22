import type { ShapContributionItem } from '../../types/research';
import styles from './ShapWaterfallChart.module.css';

interface ShapWaterfallChartProps {
  contributions: ShapContributionItem[];
  baseValue: number;
  class1Probability: number;
}

export function ShapWaterfallChart({
  contributions,
  baseValue,
  class1Probability,
}: ShapWaterfallChartProps) {
  const maxAbs = Math.max(
    ...contributions.map((item) => Math.abs(item.shap_value)),
    0.01
  );

  return (
    <figure className={styles.wrapper}>
      <figcaption className={styles.caption}>
        <strong>Local SHAP Attribution (Class-1 Probability Space):</strong> Baseline{' '}
        <code>{baseValue.toFixed(4)}</code> → Predicted Selector-1 Probability{' '}
        <code>{class1Probability.toFixed(4)}</code>
      </figcaption>

      <div className={styles.legend} aria-hidden="true">
        <span className={styles.legendItem}>
          <span className={`${styles.swatch} ${styles.posSwatch}`} />
          Increases Selector-1 probability (+)
        </span>
        <span className={styles.legendItem}>
          <span className={`${styles.swatch} ${styles.negSwatch}`} />
          Decreases Selector-1 probability (−)
        </span>
      </div>

      <div className={styles.rows} role="list" aria-label="Feature SHAP contributions">
        {contributions.map((item) => {
          const widthPct = Math.min(100, (Math.abs(item.shap_value) / maxAbs) * 100);
          const isPositive = item.shap_value >= 0;
          return (
            <div key={item.feature} className={styles.row} role="listitem">
              <div className={styles.featureMeta}>
                <span className={styles.rankBadge}>#{item.rank}</span>
                <div>
                  <div className={styles.featureName}>{item.feature}</div>
                  <div className={styles.featureVal}>
                    Input: <code>{item.value ?? 'N/A'}</code>
                  </div>
                </div>
              </div>

              <div className={styles.divergingTrack} aria-hidden="true">
                <div className={styles.negHalf}>
                  {!isPositive ? (
                    <div
                      className={styles.negBar}
                      style={{ width: `${widthPct.toFixed(1)}%` }}
                    />
                  ) : null}
                </div>
                <div className={styles.centerLine} />
                <div className={styles.posHalf}>
                  {isPositive ? (
                    <div
                      className={styles.posBar}
                      style={{ width: `${widthPct.toFixed(1)}%` }}
                    />
                  ) : null}
                </div>
              </div>

              <div
                className={`${styles.valueLabel} ${
                  isPositive ? styles.posText : styles.negText
                }`}
              >
                {item.shap_value >= 0 ? '+' : ''}
                {item.shap_value.toFixed(4)}
              </div>
            </div>
          );
        })}
      </div>
    </figure>
  );
}
