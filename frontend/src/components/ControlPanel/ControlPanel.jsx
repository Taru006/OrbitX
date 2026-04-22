/**
 * ControlPanel v2 — Left sidebar
 * Better alignment, refined color scheme
 */

import { useState } from "react";
import "./ControlPanel.css";

export default function ControlPanel({
  onRunDemo,
  onStartStream,
  onStopStream,
  onSetSpeed,
  onResetStream,
  loading,
  streaming,
  simResult,
}) {
  const [params, setParams] = useState({
    n: 20,
    seed: 42,
    threshold_km: 100,
    hours: 24,
  });
  const [speed, setSpeedLocal] = useState(120);

  function set(key, val) {
    setParams((p) => ({ ...p, [key]: val }));
  }

  function handleSpeedChange(e) {
    const v = Number(e.target.value);
    setSpeedLocal(v);
    onSetSpeed?.(v);
  }

  return (
    <div className="control-panel">

      {/* ─── Simulation Parameters ─── */}
      <div className="panel-section">
        <div className="section-title">Simulation</div>

        <div className="param-grid">
          <div className="input-group">
            <label className="input-label">Satellites (N)</label>
            <input
              className="input-field"
              type="number"
              min={2}
              max={1000}
              value={params.n}
              onChange={(e) => set("n", Number(e.target.value))}
            />
          </div>

          <div className="input-group">
            <label className="input-label">Seed</label>
            <input
              className="input-field"
              type="number"
              value={params.seed}
              onChange={(e) => set("seed", Number(e.target.value))}
            />
          </div>
        </div>

        <div className="input-group">
          <div className="param-row-label">
            <label className="input-label">Threshold</label>
            <span className="param-value">{params.threshold_km} km</span>
          </div>
          <input
            className="slider"
            type="range"
            min={10}
            max={500}
            step={5}
            value={params.threshold_km}
            onChange={(e) => set("threshold_km", Number(e.target.value))}
          />
        </div>

        <div className="input-group" style={{ marginBottom: 0 }}>
          <div className="param-row-label">
            <label className="input-label">Window</label>
            <span className="param-value">{params.hours} h</span>
          </div>
          <input
            className="slider"
            type="range"
            min={1}
            max={72}
            step={1}
            value={params.hours}
            onChange={(e) => set("hours", Number(e.target.value))}
          />
        </div>

        <button
          id="run-simulation-btn"
          className="btn btn-primary run-btn"
          onClick={() => onRunDemo(params)}
          disabled={loading}
        >
          {loading ? (
            <>
              <div className="spinner" style={{ width: 12, height: 12, borderWidth: 2 }} />
              Computing…
            </>
          ) : (
            <>🛰 Run Simulation</>
          )}
        </button>
      </div>

      {/* ─── Stream Controls ─── */}
      {simResult && (
        <div className="panel-section animate-in">
          <div className="section-title">Real-Time Stream</div>

          <div className="input-group" style={{ marginBottom: 10 }}>
            <div className="param-row-label">
              <label className="input-label">Speed</label>
              <span className="param-value">{speed}×</span>
            </div>
            <input
              className="slider"
              type="range"
              min={10}
              max={1000}
              step={10}
              value={speed}
              onChange={handleSpeedChange}
            />
          </div>

          <div className="stream-btns">
            {!streaming ? (
              <button
                id="start-stream-btn"
                className="btn btn-primary"
                style={{ flex: 1 }}
                onClick={() => onStartStream({ speed })}
              >
                ▶ Start
              </button>
            ) : (
              <button
                id="stop-stream-btn"
                className="btn btn-danger"
                style={{ flex: 1 }}
                onClick={onStopStream}
              >
                ⏹ Stop
              </button>
            )}
            <button
              id="reset-stream-btn"
              className="btn btn-ghost btn-icon"
              onClick={() => onResetStream(0)}
              title="Reset to T+0"
            >
              ↺
            </button>
          </div>
        </div>
      )}

      {/* ─── Algorithm Pipeline ─── */}
      <div className="panel-section">
        <div className="section-title">Algorithm Pipeline</div>
        <div className="algo-pipeline">
          {[
            { n: 1, title: "Sweep Line", desc: "O(n log n)", detail: "Sorted-X sliding window", done: !!simResult },
            { n: 2, title: "Interval Tree", desc: "O(log n + k)", detail: "Augmented BST queries", done: !!simResult },
            { n: 3, title: "Greedy Schedule", desc: "O(n log n)", detail: "Earliest finish time", done: !!simResult },
          ].map((step, i) => (
            <div key={i} className={`algo-step ${step.done ? "done" : ""}`}>
              <div className={`algo-num ${step.done ? "done" : ""}`}>{step.n}</div>
              <div className="algo-info">
                <div className="algo-title">{step.title}</div>
                <div className="algo-meta">
                  <code className="algo-complexity">{step.desc}</code>
                  <span className="algo-detail"> · {step.detail}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ─── System Info ─── */}
      {simResult && (
        <div className="panel-section animate-in">
          <div className="section-title">Last Run</div>
          <div className="data-row">
            <span className="key">Satellites</span>
            <span className="val info">{simResult.satellite_count}</span>
          </div>
          <div className="data-row">
            <span className="key">Window</span>
            <span className="val">{simResult.simulation_window_hours} h</span>
          </div>
          <div className="data-row">
            <span className="key">Risks found</span>
            <span className={`val ${simResult.statistics.total_collisions > 0 ? "danger" : "safe"}`}>
              {simResult.statistics.total_collisions}
            </span>
          </div>
          <div className="data-row">
            <span className="key">Resolved</span>
            <span className="val safe">{simResult.statistics.manoeuvres_scheduled}</span>
          </div>
        </div>
      )}
    </div>
  );
}
