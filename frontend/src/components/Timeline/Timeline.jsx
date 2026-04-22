/**
 * Timeline Component v2
 * =====================
 * SVG-based timeline — muted, professional color palette.
 * - Red bars: collision risk windows
 * - Green bars: scheduled avoidance manoeuvres
 * - Per-satellite row layout
 */

import { useMemo } from "react";
import "./Timeline.css";

const ROW_HEIGHT = 28;
const ROW_GAP = 6;
const LABEL_WIDTH = 90;
const PADDING = { top: 24, bottom: 10, left: LABEL_WIDTH, right: 16 };

function formatHours(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return m === 0 ? `${h}h` : `${h}h${String(m).padStart(2,'0')}m`;
}

function TimeAxis({ width, tMin, tMax, height }) {
  const ticks = [];
  const range = tMax - tMin;
  const step = range / 8;
  for (let i = 0; i <= 8; i++) {
    const t = tMin + i * step;
    const x = PADDING.left + ((t - tMin) / range) * width;
    ticks.push({ t, x });
  }
  return (
    <g>
      {ticks.map(({ t, x }, i) => (
        <g key={i}>
          <line x1={x} y1={PADDING.top} x2={x} y2={height - PADDING.bottom} stroke="rgba(74,154,190,0.07)" strokeWidth={1} />
          <text x={x} y={15} textAnchor="middle" fill="#2e4a62" fontSize={9} fontFamily="JetBrains Mono">
            {formatHours(t)}
          </text>
        </g>
      ))}
    </g>
  );
}

export default function Timeline({ simResult, streamFrame, onSelectCollision }) {
  const { collisions = [], schedule = [] } = simResult || {};

  // Collect all satellites to show in the timeline
  const satellites = useMemo(() => {
    if (simResult?.orbit_paths) {
      return Object.keys(simResult.orbit_paths).sort();
    }
    return [];
  }, [simResult]);

  const tMin = 0;
  const tMax = simResult?.simulation_window_hours
    ? simResult.simulation_window_hours * 3600
    : 86400;

  const svgWidth = 600;
  const chartWidth = svgWidth - PADDING.left - PADDING.right;
  const numRows = Math.max(satellites.length, 1);
  const svgHeight = PADDING.top + PADDING.bottom + numRows * (ROW_HEIGHT + ROW_GAP);

  // x-coordinate from time
  function xFromT(t) {
    return PADDING.left + ((t - tMin) / (tMax - tMin)) * chartWidth;
  }

  // Current time cursor
  const currentT = streamFrame?.t;

  // Build manoeuvre lookup by satellite
  const manoeuvresBySat = useMemo(() => {
    const map = {};
    schedule.forEach((m) => {
      if (!map[m.satellite_id]) map[m.satellite_id] = [];
      map[m.satellite_id].push(m);
    });
    return map;
  }, [schedule]);

  if (!simResult) {
    return (
      <div className="timeline-empty">
        <span className="empty-icon">📊</span>
        <p>Run a simulation to see the collision timeline</p>
      </div>
    );
  }

  return (
    <div className="timeline-wrapper">
      <div className="timeline-container">
        <svg
          className="timeline-svg"
          width={svgWidth}
          height={svgHeight}
          viewBox={`0 0 ${svgWidth} ${svgHeight}`}
          preserveAspectRatio="xMidYMid meet"
        >
          {/* Background */}
          <rect width={svgWidth} height={svgHeight} fill="transparent" />

          {/* Time axis */}
          <TimeAxis width={chartWidth} tMin={tMin} tMax={tMax} height={svgHeight} />

          {/* Rows per satellite */}
          {satellites.map((satId, rowIdx) => {
            const y = PADDING.top + rowIdx * (ROW_HEIGHT + ROW_GAP);
            const isActive = streamFrame?.active_collisions?.some(
              (k) => k.includes(satId)
            );

            return (
              <g key={satId}>
                {/* Row background */}
                <rect
                  x={PADDING.left}
                  y={y}
                  width={chartWidth}
                  height={ROW_HEIGHT}
                  fill={isActive ? "rgba(192,57,43,0.05)" : "rgba(11,21,38,0.5)"}
                  rx={2}
                />

                {/* Label */}
                <text
                  x={PADDING.left - 6}
                  y={y + ROW_HEIGHT / 2 + 4}
                  textAnchor="end"
                  fill={isActive ? "#d06050" : "#2e4a62"}
                  fontSize={9}
                  fontFamily="JetBrains Mono"
                  fontWeight={isActive ? "600" : "normal"}
                >
                  {satId.length > 10 ? satId.slice(0, 10) : satId}
                </text>

                {/* Collision intervals for this satellite */}
                {collisions
                  .filter((c) => c.satellite_a === satId || c.satellite_b === satId)
                  .map((c, ci) => {
                    const x1 = xFromT(c.start_time);
                    const x2 = xFromT(c.end_time);
                    const w = Math.max(x2 - x1, 3);
                    return (
                      <g key={ci} onClick={() => onSelectCollision?.(c)} style={{ cursor: "pointer" }}>
                        <rect
                          x={x1}
                          y={y + 3}
                          width={w}
                          height={ROW_HEIGHT - 6}
                          fill="rgba(192,57,43,0.3)"
                          rx={2}
                          stroke="rgba(192,57,43,0.6)"
                          strokeWidth={0.5}
                        />
                        <title>{`${c.satellite_a} ↔ ${c.satellite_b} | ${c.min_distance.toFixed(1)}km`}</title>
                      </g>
                    );
                  })}

                {/* Manoeuvre intervals for this satellite */}
                {(manoeuvresBySat[satId] || []).map((m, mi) => {
                  const x1 = xFromT(m.start_time);
                  const x2 = xFromT(m.end_time);
                  const w = Math.max(x2 - x1, 3);
                  return (
                    <rect
                      key={mi}
                      x={x1}
                      y={y + ROW_HEIGHT / 2 - 2}
                      width={w}
                      height={5}
                      fill="rgba(61,158,107,0.6)"
                      rx={2}
                      stroke="rgba(61,158,107,0.8)"
                      strokeWidth={0.5}
                    />
                  );
                })}
              </g>
            );
          })}

          {/* Current time cursor */}
          {currentT !== undefined && currentT >= tMin && currentT <= tMax && (
            <g>
              <line
                x1={xFromT(currentT)}
                y1={PADDING.top}
                x2={xFromT(currentT)}
                y2={svgHeight - PADDING.bottom}
                stroke="#4a9abe"
                strokeWidth={1}
                strokeDasharray="3,3"
                opacity={0.7}
              />
              <rect
                x={xFromT(currentT) - 18}
                y={6}
                width={36}
                height={12}
                fill="#3d7ab5"
                rx={2}
              />
              <text
                x={xFromT(currentT)}
                y={15}
                textAnchor="middle"
                fill="#c8dff0"
                fontSize={8}
                fontFamily="JetBrains Mono"
                fontWeight="500"
              >
                {formatHours(currentT)}
              </text>
            </g>
          )}
        </svg>
      </div>

      {/* Legend */}
      <div className="timeline-legend">
        <div className="tl-legend-item">
          <div className="tl-legend-color" style={{ background: "rgba(192,57,43,0.4)", border: "1px solid rgba(192,57,43,0.5)" }} />
          <span>Collision Risk</span>
        </div>
        <div className="tl-legend-item">
          <div className="tl-legend-color" style={{ background: "rgba(61,158,107,0.5)", border: "1px solid rgba(61,158,107,0.6)" }} />
          <span>Scheduled Manoeuvre</span>
        </div>
        <div className="tl-legend-item">
          <div className="tl-legend-color" style={{ background: "#3d7ab5", width: 2, borderRadius: 1 }} />
          <span>Current Time</span>
        </div>
      </div>
    </div>
  );
}
