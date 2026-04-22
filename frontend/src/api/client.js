/**
 * OrbitX API Client
 * Wraps backend REST endpoints + WebSocket.
 */

import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1";
const WS_URL = (import.meta.env.VITE_WS_URL || "ws://localhost:8000/api/v1") + "/stream";

const client = axios.create({ baseURL: BASE_URL, timeout: 60000 });

// ─── REST ─────────────────────────────────────────────────────────────────────

export async function runSimulation(payload) {
  const { data } = await client.post("/simulate", payload);
  return data;
}

export async function getCollisions() {
  const { data } = await client.get("/collisions");
  return data;
}

export async function getSchedule() {
  const { data } = await client.get("/schedule");
  return data;
}

export async function runDemo({ n = 20, seed = 42, threshold_km = 100, hours = 24 } = {}) {
  const { data } = await client.get("/demo", {
    params: { n, seed, threshold_km, hours },
  });
  return data;
}

// ─── WebSocket ────────────────────────────────────────────────────────────────

export function createStreamSocket({ onFrame, onError, onClose } = {}) {
  let ws = null;
  let closed = false;

  function connect(config = {}) {
    ws = new WebSocket(WS_URL);
    ws.onopen = () => {
      ws.send(JSON.stringify(config));
    };
    ws.onmessage = (evt) => {
      try {
        const frame = JSON.parse(evt.data);
        onFrame?.(frame);
      } catch (e) {
        onError?.(e);
      }
    };
    ws.onerror = (e) => onError?.(e);
    ws.onclose = () => {
      if (!closed) onClose?.();
    };
  }

  function setSpeed(speed) {
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ speed }));
    }
  }

  function reset(t = 0) {
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ t_reset: t }));
    }
  }

  function disconnect() {
    closed = true;
    ws?.close();
  }

  return { connect, setSpeed, reset, disconnect };
}
