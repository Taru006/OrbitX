/**
 * ResultsPanel v2 — Right sidebar
 * Refined colors, better data density
 */

import { useState } from "react";
import "./ResultsPanel.css";

function fmtTime(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

function PriorityBadge({ p }) {
  const cls = p <= 2 ? "badge-red" : p <= 4 ? "badge-orange" : "badge-blue";
  return <span className={`badge ${cls}`}>P{p}</span>;
}

// ─── TabBar ──────────────────────────────────────────────────────────────────

function TabBar({ tabs, active, onSelect }) {
  return (
    <div className="tab-bar">
      {tabs.map((t) => (
        <button
          key={t.id}
          id={`tab-${t.id}`}
          className={`tab-btn${active === t.id ? " active" : ""}`}
          onClick={() => onSelect(t.id)}
        >
          {t.label}
          {t.count != null && (
            <span className={`tab-badge${t.danger ? " danger" : ""}`}>{t.count}</span>
          )}
        </button>
      ))}
    </div>
  );
}

// ─── Collisions ──────────────────────────────────────────────────────────────

function CollisionsTab({ collisions, selected, onSelect }) {
  if (!collisions?.length) {
    return (
      <div className="empty-state">
        <div className="empty-icon">✅</div>
        <p>No collision risks detected</p>
      </div>
    );
  }

  return (
    <div className="collision-list scroll-area">
      {collisions.map((c, i) => {
        const isSel =
          selected &&
          selected.satellite_a === c.satellite_a &&
          selected.satellite_b === c.satellite_b;
        return (
          <div
            key={i}
            id={`collision-${i}`}
            className={`collision-item${isSel ? " selected" : ""}`}
            onClick={() => onSelect(c)}
          >
            <div className="collision-pair">
              {c.satellite_a} ↔ {c.satellite_b}
            </div>
            <div className="data-row">
              <span className="key">Min distance</span>
              <span className={`val ${c.min_distance < 30 ? "danger" : "info"}`}>
                {c.min_distance.toFixed(1)} km
              </span>
            </div>
            <div className="data-row">
              <span className="key">Window</span>
              <span className="val">{fmtTime(c.start_time)} – {fmtTime(c.end_time)}</span>
            </div>
            <div className="item-footer">
              <PriorityBadge p={c.priority} />
              <span className="badge badge-red">⚠ Risk</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─── Schedule ─────────────────────────────────────────────────────────────────

function ScheduleTab({ schedule }) {
  if (!schedule?.length) {
    return (
      <div className="empty-state">
        <div className="empty-icon">📋</div>
        <p>No manoeuvres scheduled</p>
      </div>
    );
  }

  return (
    <div className="manoeuvre-list scroll-area">
      {schedule.map((m, i) => (
        <div key={i} id={`manoeuvre-${i}`} className="manoeuvre-item">
          <div className="manoeuvre-id">{m.manoeuvre_id}</div>
          <div className="data-row">
            <span className="key">Satellite</span>
            <span className="val info">{m.satellite_id}</span>
          </div>
          <div className="data-row">
            <span className="key">Slot</span>
            <span className="val">{fmtTime(m.start_time)} – {fmtTime(m.end_time)}</span>
          </div>
          <div className="data-row">
            <span className="key">Fuel</span>
            <span className="val">{m.fuel_cost.toFixed(3)} u</span>
          </div>
          <div className="item-footer">
            <PriorityBadge p={m.priority} />
            <span className="badge badge-green">✓ Scheduled</span>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Stats ────────────────────────────────────────────────────────────────────

function StatsTab({ simResult }) {
  if (!simResult) {
    return (
      <div className="empty-state">
        <div className="empty-icon">📊</div>
        <p>Run a simulation to see statistics</p>
      </div>
    );
  }
  const s = simResult.statistics;
  const pct = (s.resolution_rate * 100).toFixed(1);

  return (
    <div className="scroll-area">
      {/* Resolution gauge */}
      <div className="gauge-card">
        <div className="gauge-header">
          <span className="gauge-label">Resolution Rate</span>
          <span className="gauge-val">{pct}%</span>
        </div>
        <div className="progress-bar" style={{ marginTop: 6 }}>
          <div
            className={`progress-fill ${s.resolution_rate >= 0.7 ? "safe" : "danger"}`}
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>

      {/* 2×2 stat grid */}
      <div className="stat-grid">
        {[
          { label: "Collisions",  value: s.total_collisions,        cls: "danger" },
          { label: "Scheduled",   value: s.manoeuvres_scheduled,    cls: "safe" },
          { label: "Unresolved",  value: s.unresolved_collisions,   cls: "orange" },
          { label: "Satellites",  value: simResult.satellite_count,  cls: "info" },
        ].map((st, i) => (
          <div key={i} className="stat-cell">
            <div className={`stat-cell-val ${st.cls}`}>{st.value}</div>
            <div className="stat-cell-label">{st.label}</div>
          </div>
        ))}
      </div>

      {/* Detail rows */}
      <div className="panel-section" style={{ padding: "10px 0 0", borderTop: "1px solid var(--border-subtle)", marginTop: 8 }}>
        <div className="data-row">
          <span className="key">Sim window</span>
          <span className="val">{simResult.simulation_window_hours} h</span>
        </div>
        <div className="data-row">
          <span className="key">Total fuel</span>
          <span className="val">{s.total_fuel_cost.toFixed(2)} u</span>
        </div>
        <div className="data-row">
          <span className="key">Avg fuel / MNV</span>
          <span className="val">{s.average_fuel_per_manoeuvre.toFixed(3)} u</span>
        </div>
      </div>

      {/* Complexity table */}
      <div className="complexity-block">
        <div className="complexity-title">Algorithm Complexity</div>
        {[
          ["Sweep Line",    "O(n log n)"],
          ["Interval Tree", "O(log n)"],
          ["Scheduler",     "O(n log n)"],
        ].map(([name, c]) => (
          <div key={name} className="complexity-row">
            <span className="complexity-name">{name}</span>
            <code className="complexity-val">{c}</code>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Main ─────────────────────────────────────────────────────────────────────

export default function ResultsPanel({ simResult, selectedCollision, onSelectCollision }) {
  const [tab, setTab] = useState("collisions");

  const tabs = [
    { id: "collisions", label: "Risks",  count: simResult?.collisions?.length ?? 0, danger: (simResult?.collisions?.length ?? 0) > 0 },
    { id: "schedule",   label: "Plan",   count: simResult?.schedule?.length ?? 0 },
    { id: "stats",      label: "Stats" },
  ];

  return (
    <div className="results-panel">
      <TabBar tabs={tabs} active={tab} onSelect={setTab} />
      <div className="tab-content">
        {tab === "collisions" && (
          <CollisionsTab
            collisions={simResult?.collisions}
            selected={selectedCollision}
            onSelect={onSelectCollision}
          />
        )}
        {tab === "schedule" && <ScheduleTab schedule={simResult?.schedule} />}
        {tab === "stats"    && <StatsTab simResult={simResult} />}
      </div>
    </div>
  );
}
