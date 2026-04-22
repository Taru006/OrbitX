/**
 * useSimulation hook
 * Manages simulation state, API calls, and streaming.
 */

import { useState, useCallback, useRef } from "react";
import { runDemo, runSimulation, createStreamSocket } from "../api/client";

const DEFAULT_PARAMS = {
  n: 20,
  seed: 42,
  threshold_km: 100,
  hours: 24,
};

export function useSimulation() {
  const [simResult, setSimResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [streamFrame, setStreamFrame] = useState(null);
  const [streaming, setStreaming] = useState(false);
  const socketRef = useRef(null);

  const runDemoSim = useCallback(async (params = {}) => {
    setLoading(true);
    setError(null);
    try {
      const result = await runDemo({ ...DEFAULT_PARAMS, ...params });
      setSimResult(result);
      return result;
    } catch (e) {
      setError(e?.response?.data?.detail || e.message || "Simulation failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const runCustomSim = useCallback(async (payload) => {
    setLoading(true);
    setError(null);
    try {
      const result = await runSimulation(payload);
      setSimResult(result);
      return result;
    } catch (e) {
      setError(e?.response?.data?.detail || e.message || "Simulation failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const startStream = useCallback((config = {}) => {
    if (socketRef.current) {
      socketRef.current.disconnect();
    }
    const socket = createStreamSocket({
      onFrame: (frame) => setStreamFrame(frame),
      onError: (e) => setError("Stream error"),
      onClose: () => setStreaming(false),
    });
    socket.connect(config);
    socketRef.current = socket;
    setStreaming(true);
  }, []);

  const stopStream = useCallback(() => {
    socketRef.current?.disconnect();
    setStreaming(false);
    setStreamFrame(null);
  }, []);

  const setStreamSpeed = useCallback((speed) => {
    socketRef.current?.setSpeed(speed);
  }, []);

  const resetStream = useCallback((t = 0) => {
    socketRef.current?.reset(t);
  }, []);

  return {
    simResult,
    loading,
    error,
    streamFrame,
    streaming,
    runDemoSim,
    runCustomSim,
    startStream,
    stopStream,
    setStreamSpeed,
    resetStream,
  };
}
