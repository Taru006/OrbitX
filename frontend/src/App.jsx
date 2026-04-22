/**
 * OrbitX — Main App v2
 * Refined layout, subdued palette, real Earth
 */

import { useState, useCallback } from "react";
import OrbitalView from "./components/OrbitalView/OrbitalView";
import ControlPanel from "./components/ControlPanel/ControlPanel";
import ResultsPanel from "./components/ResultsPanel/ResultsPanel";
import Timeline from "./components/Timeline/Timeline";
import { useSimulation } from "./hooks/useSimulation";
import "./App.css";

export default function App() {
  const {
    simResult,
    loading,
    error,
    streamFrame,
    streaming,
    runDemoSim,
    startStream,
    stopStream,
    setStreamSpeed,
    resetStream,
  } = useSimulation();

  const [selectedCollision, setSelectedCollision] = useState(null);

  const handleRunDemo = useCallback(async (params) => {
    setSelectedCollision(null);
    await runDemoSim(params);
  }, [runDemoSim]);

  const handleSelectCollision = useCallback((c) => {
    setSelectedCollision((prev) =>
      prev && prev.satellite_a === c.satellite_a && prev.satellite_b === c.satellite_b
        ? null
        : c
    );
  }, []);

  const collisionCount = simResult?.collisions?.length ?? 0;
  const scheduleCount  = simResult?.schedule?.length ?? 0;
  const satCount       = simResult?.satellite_count ?? 0;
  const resolutionRate = simResult?.statistics?.resolution_rate;

  return (
    <>
      <div className="starfield" />
      <div className="starfield-dots" />

      <div className="app-layout">

        {/* ── Header ──────────────────────────────────────── */}
        <header className="header">
          {/* Logo */}
          <div className="header-logo">
            <div className="logo-icon">🛰</div>
            <div>
              <div className="logo-text">OrbitX</div>
              <div className="logo-sub">Collision Avoidance System</div>
            </div>
          </div>

          {/* Centre stats */}
          <div className="header-stats">
            <div className="header-stat">
              <span className={`stat-value ${satCount > 0 ? "info" : ""}`}>{satCount || "—"}</span>
              <span className="stat-label">Satellites</span>
            </div>
            <div className="header-stat">
              <span className={`stat-value ${collisionCount > 0 ? "danger" : ""}`}>
                {simResult ? collisionCount : "—"}
              </span>
              <span className="stat-label">Risk Events</span>
            </div>
            <div className="header-stat">
              <span className={`stat-value ${scheduleCount > 0 ? "safe" : ""}`}>
                {simResult ? scheduleCount : "—"}
              </span>
              <span className="stat-label">Manoeuvres</span>
            </div>
            <div className="header-stat">
              <span className={`stat-value ${resolutionRate != null ? "safe" : ""}`}>
                {resolutionRate != null
                  ? `${(resolutionRate * 100).toFixed(0)}%`
                  : "—"}
              </span>
              <span className="stat-label">Resolved</span>
            </div>
          </div>

          {/* Right controls */}
          <div className="header-controls">
            {error && <div className="error-toast">⚠ {error}</div>}
            <div className="status-indicator">
              <div className={`status-dot ${streaming ? "active" : simResult ? "idle" : "idle"}`} />
              <span className="status-label">
                {streaming ? "Streaming" : simResult ? "Simulation Ready" : "Idle"}
              </span>
            </div>
          </div>
        </header>

        {/* ── Left panel ──────────────────────────────────── */}
        <aside className="panel-left">
          <ControlPanel
            onRunDemo={handleRunDemo}
            onStartStream={startStream}
            onStopStream={stopStream}
            onSetSpeed={setStreamSpeed}
            onResetStream={resetStream}
            loading={loading}
            streaming={streaming}
            simResult={simResult}
          />
        </aside>

        {/* ── Center (3D + Timeline) ───────────────────────── */}
        <main className="panel-center">
          <div className="orbital-area">
            <OrbitalView
              simResult={simResult}
              streamFrame={streamFrame}
              selectedCollision={selectedCollision}
            />

            {/* Empty state */}
            {!simResult && !loading && (
              <div className="overlay">
                <div className="overlay-glass animate-in">
                  <div style={{ fontSize: 44, marginBottom: 14 }}>🛰️</div>
                  <h2 style={{ marginBottom: 8, fontSize: 18, color: "var(--text-primary)" }}>
                    Mission Control
                  </h2>
                  <p style={{ color: "var(--text-secondary)", fontSize: 12, lineHeight: 1.6, maxWidth: 310 }}>
                    Set your simulation parameters in the left panel and click{" "}
                    <strong style={{ color: "var(--accent-primary)" }}>Run Simulation</strong>{" "}
                    to begin LEO collision detection.
                  </p>
                  <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap", justifyContent: "center" }}>
                    {["Sweep Line O(n log n)", "Interval Tree O(log n)", "Greedy Scheduler"].map((s) => (
                      <span key={s} className="badge badge-blue" style={{ fontSize: 10 }}>{s}</span>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Loading state */}
            {loading && (
              <div className="overlay">
                <div className="overlay-glass">
                  <div className="spinner" style={{ margin: "0 auto 14px" }} />
                  <p style={{ color: "var(--text-secondary)", fontSize: 12 }}>Running simulation…</p>
                  <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 5 }}>
                    Sweep line → Interval tree → Scheduler
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* Timeline strip */}
          <div className="timeline-area">
            <div className="timeline-header">
              <span className="section-title" style={{ marginBottom: 0 }}>
                Collision Timeline
              </span>
              {simResult && (
                <span className="badge badge-blue" style={{ fontSize: 9.5 }}>
                  {simResult.simulation_window_hours}h window
                </span>
              )}
            </div>
            <Timeline
              simResult={simResult}
              streamFrame={streamFrame}
              onSelectCollision={handleSelectCollision}
            />
          </div>
        </main>

        {/* ── Right panel ─────────────────────────────────── */}
        <aside className="panel-right">
          <ResultsPanel
            simResult={simResult}
            selectedCollision={selectedCollision}
            onSelectCollision={handleSelectCollision}
          />
        </aside>
      </div>
    </>
  );
}
