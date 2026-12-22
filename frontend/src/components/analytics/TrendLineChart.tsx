import { useId } from 'react';
import type { TrendPoint } from '../../types/research';
import styles from './ChartShared.module.css';

interface TrendLineChartProps {
  title: string;
  caption: string;
  unitLabel: string;
  points: TrendPoint[];
}

const SERIES_COLORS = [
  '#0f766e',
  '#0072b2',
  '#b45309',
  '#b42318',
  '#0284c7',
  '#6b21a8',
  '#15803d',
];

export function TrendLineChart({
  title,
  caption,
  unitLabel,
  points,
}: TrendLineChartProps) {
  const titleId = useId();

  if (points.length === 0) {
    return (
      <div className={styles.emptyChart} role="status">
        No trend observations matched the active filters.
      </div>
    );
  }

  const years = Array.from(new Set(points.map((p) => p.year))).sort((a, b) => a - b);
  const grouped = new Map<string, { name: string; pts: TrendPoint[] }>();
  for (const pt of points) {
    const existing = grouped.get(pt.spatial_code);
    if (existing) {
      existing.pts.push(pt);
    } else {
      grouped.set(pt.spatial_code, { name: pt.spatial_name, pts: [pt] });
    }
  }

  const seriesEntries = Array.from(grouped.entries())
    .slice(0, 7)
    .map(([code, data], idx) => ({
      code,
      name: data.name,
      color: SERIES_COLORS[idx % SERIES_COLORS.length],
      pts: [...data.pts].sort((a, b) => a.year - b.year),
    }));

  const allValues = seriesEntries.flatMap((s) => s.pts.map((p) => p.rate_per_100k));
  const rawMin = Math.min(...allValues);
  const rawMax = Math.max(...allValues);
  const yMin = Math.max(0, Math.floor(rawMin * 0.85));
  const yMax = Math.max(yMin + 1, Math.ceil(rawMax * 1.1));

  const width = 680;
  const height = 270;
  const padLeft = 52;
  const padRight = 24;
  const padTop = 18;
  const padBottom = 38;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const xPos = (year: number): number => {
    if (years.length <= 1) return padLeft + plotW / 2;
    const minYear = years[0];
    const maxYear = years[years.length - 1];
    return padLeft + ((year - minYear) / Math.max(1, maxYear - minYear)) * plotW;
  };

  const yPos = (val: number): number => {
    return padTop + plotH - ((val - yMin) / Math.max(1e-6, yMax - yMin)) * plotH;
  };

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => yMin + t * (yMax - yMin));

  return (
    <figure className={styles.figure}>
      <figcaption className={styles.figcaption}>
        <strong className={styles.figureTitle}>{title}</strong>
        <span className={styles.figureCaption}>{caption}</span>
      </figcaption>

      <div className={styles.legendRow}>
        {seriesEntries.map((entry) => (
          <span key={entry.code} className={styles.legendPill}>
            <span
              className={styles.legendSwatch}
              style={{ backgroundColor: entry.color }}
              aria-hidden="true"
            />
            {entry.name} ({entry.code})
          </span>
        ))}
      </div>

      <div className={styles.svgWrap}>
        <svg
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-labelledby={titleId}
          className={styles.svgChart}
        >
          <title id={titleId}>
            {title} — {unitLabel}
          </title>

          {yTicks.map((tick) => {
            const y = yPos(tick);
            return (
              <g key={tick.toFixed(2)}>
                <line
                  x1={padLeft}
                  y1={y}
                  x2={width - padRight}
                  y2={y}
                  stroke="#d9e2ec"
                  strokeDasharray="3 3"
                />
                <text
                  x={padLeft - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#475569"
                >
                  {tick.toFixed(1)}
                </text>
              </g>
            );
          })}

          {years.map((yr) => (
            <text
              key={yr}
              x={xPos(yr)}
              y={height - 12}
              textAnchor="middle"
              fontSize="11"
              fill="#475569"
            >
              {yr}
            </text>
          ))}

          {seriesEntries.map((entry) => {
            const pathD = entry.pts
              .map(
                (pt, idx) =>
                  `${idx === 0 ? 'M' : 'L'} ${xPos(pt.year).toFixed(1)} ${yPos(pt.rate_per_100k).toFixed(1)}`
              )
              .join(' ');
            return (
              <g key={entry.code}>
                <path
                  d={pathD}
                  fill="none"
                  stroke={entry.color}
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />
                {entry.pts.map((pt) => (
                  <circle
                    key={`${entry.code}-${pt.year}`}
                    cx={xPos(pt.year)}
                    cy={yPos(pt.rate_per_100k)}
                    r="3.8"
                    fill="#ffffff"
                    stroke={entry.color}
                    strokeWidth="2.2"
                  >
                    <title>
                      {entry.name} ({pt.year}): {pt.rate_per_100k.toFixed(2)} {unitLabel}
                    </title>
                  </circle>
                ))}
              </g>
            );
          })}
        </svg>
      </div>
    </figure>
  );
}
