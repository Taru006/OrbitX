/**
 * OrbitalView — Three.js 3D Visualization (v3)
 * =============================================
 * Real Earth using procedural canvas texture (always works, no CDN needed)
 * + attempts to overlay NASA texture when available
 */

import { useRef, useMemo, useEffect, useState, Suspense } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { OrbitControls, Stars } from "@react-three/drei";
import * as THREE from "three";
import "./OrbitalView.css";

const SCALE = 1 / 6371;

// ─── Procedural Earth Texture (canvas-based, always works) ────────────────────

function createEarthTexture() {
  const SIZE = 1024;
  const canvas = document.createElement("canvas");
  canvas.width = SIZE;
  canvas.height = SIZE / 2;
  const ctx = canvas.getContext("2d");

  // Deep ocean base
  const oceanGrad = ctx.createLinearGradient(0, 0, 0, canvas.height);
  oceanGrad.addColorStop(0, "#1a4a7a");
  oceanGrad.addColorStop(0.5, "#0f3460");
  oceanGrad.addColorStop(1, "#1a4a7a");
  ctx.fillStyle = oceanGrad;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Continent-like blobs using bezier curves
  ctx.fillStyle = "#3d6e45";
  ctx.globalAlpha = 0.9;

  // Africa + Europe (center-right)
  ctx.beginPath();
  ctx.ellipse(580, 200, 60, 100, 0.3, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(560, 140, 40, 35, -0.2, 0, Math.PI * 2);
  ctx.fill();

  // Americas (left side)
  ctx.beginPath();
  ctx.ellipse(160, 140, 50, 70, 0.1, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(185, 240, 35, 65, -0.15, 0, Math.PI * 2);
  ctx.fill();

  // Asia (top right + center)
  ctx.beginPath();
  ctx.ellipse(720, 130, 130, 65, 0.1, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(800, 200, 60, 35, 0.2, 0, Math.PI * 2);
  ctx.fill();

  // Australia
  ctx.beginPath();
  ctx.ellipse(820, 270, 45, 30, 0.1, 0, Math.PI * 2);
  ctx.fill();

  // Antarctica (bottom)
  ctx.fillStyle = "#d0dde8";
  ctx.globalAlpha = 0.85;
  ctx.beginPath();
  ctx.ellipse(SIZE / 2, canvas.height - 15, 300, 28, 0, 0, Math.PI * 2);
  ctx.fill();

  // Arctic (top)
  ctx.beginPath();
  ctx.ellipse(SIZE / 2, 8, 200, 16, 0, 0, Math.PI * 2);
  ctx.fill();

  // Continent variation (highlands / desert browns)
  ctx.fillStyle = "#7a5c3a";
  ctx.globalAlpha = 0.45;
  ctx.beginPath();
  ctx.ellipse(590, 185, 30, 50, 0.2, 0, Math.PI * 2); // Sahara
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(760, 155, 50, 25, 0.1, 0, Math.PI * 2); // Central Asia
  ctx.fill();

  // Cloud layer (subtle white wisps)
  ctx.fillStyle = "#ffffff";
  ctx.globalAlpha = 0.18;
  for (let i = 0; i < 18; i++) {
    const x = (Math.sin(i * 137.5) * 0.5 + 0.5) * canvas.width;
    const y = (Math.cos(i * 97.3) * 0.4 + 0.5) * canvas.height;
    const rx = 30 + Math.sin(i * 53) * 25;
    const ry = 10 + Math.cos(i * 71) * 8;
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, i * 0.4, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.globalAlpha = 1;
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = THREE.RepeatWrapping;
  return texture;
}

function createNormalMap() {
  const SIZE = 512;
  const canvas = document.createElement("canvas");
  canvas.width = SIZE;
  canvas.height = SIZE / 2;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#8080ff"; // Flat normal (pointing outward)
  ctx.fillRect(0, 0, SIZE, SIZE / 2);
  const texture = new THREE.CanvasTexture(canvas);
  return texture;
}

// ─── Earth Component ──────────────────────────────────────────────────────────

function Earth() {
  const groupRef  = useRef();
  const cloudsRef = useRef();

  // Build procedural texture once
  const earthTexture = useMemo(() => createEarthTexture(), []);

  // Try loading real NASA texture on top (progressive enhancement)
  const [realTexture, setRealTexture] = useState(null);

  useEffect(() => {
    const loader = new THREE.TextureLoader();
    const URLS = [
      "https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/textures/planets/earth_atmos_2048.jpg",
      "https://threejs.org/examples/textures/planets/earth_atmos_2048.jpg",
    ];

    let cancelled = false;
    const tryNext = (idx) => {
      if (idx >= URLS.length || cancelled) return;
      loader.load(
        URLS[idx],
        (tex) => { if (!cancelled) setRealTexture(tex); },
        undefined,
        () => tryNext(idx + 1)    // on error, try next URL
      );
    };
    tryNext(0);
    return () => { cancelled = true; };
  }, []);

  // Slow rotation
  useFrame((_, delta) => {
    if (groupRef.current)  groupRef.current.rotation.y  += delta * 0.04;
    if (cloudsRef.current) cloudsRef.current.rotation.y += delta * 0.048;
  });

  // Use real texture if loaded, otherwise procedural
  const activeTexture = realTexture || earthTexture;

  return (
    <group ref={groupRef}>
      {/* ── Main globe ── */}
      <mesh>
        <sphereGeometry args={[1, 64, 64]} />
        <meshPhongMaterial
          map={activeTexture}
          specular={new THREE.Color(0x224466)}
          shininess={15}
          bumpScale={0.02}
        />
      </mesh>

      {/* ── Cloud wisps (separate slow rotation) ── */}
      <mesh ref={cloudsRef}>
        <sphereGeometry args={[1.012, 48, 48]} />
        <meshPhongMaterial
          color="#e8f0f8"
          transparent
          opacity={0.12}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>

      {/* ── Atmosphere fringe (Rayleigh scatter) ── */}
      <mesh>
        <sphereGeometry args={[1.06, 32, 32]} />
        <meshPhongMaterial
          color="#3a6fa0"
          transparent
          opacity={0.08}
          side={THREE.BackSide}
          depthWrite={false}
        />
      </mesh>

      {/* ── City-lights glow (very subtle warm fill) ── */}
      <mesh>
        <sphereGeometry args={[1.001, 32, 32]} />
        <meshBasicMaterial
          color="#ffcc66"
          transparent
          opacity={0.015}
          depthWrite={false}
        />
      </mesh>
    </group>
  );
}

// ─── Orbit Path ──────────────────────────────────────────────────────────────

function OrbitPath({ points, color = "#4a9abe" }) {
  const geometry = useMemo(() => {
    const verts = points.map(([x, y, z]) =>
      new THREE.Vector3(x * SCALE, y * SCALE, z * SCALE)
    );
    return new THREE.BufferGeometry().setFromPoints(verts);
  }, [points]);

  return (
    <line geometry={geometry}>
      <lineBasicMaterial color={color} transparent opacity={0.2} />
    </line>
  );
}

// ─── Satellite ───────────────────────────────────────────────────────────────

function SatelliteMesh({ position, color, isColliding, selected }) {
  const meshRef = useRef();
  const glowRef = useRef();

  const scaledPos = useMemo(() => {
    if (!position) return null;
    return [position.x * SCALE, position.y * SCALE, position.z * SCALE];
  }, [position]);

  useFrame((_, delta) => {
    if (meshRef.current) meshRef.current.rotation.y += delta * 1.5;
    if (isColliding && glowRef.current) {
      glowRef.current.material.opacity = 0.12 + 0.1 * Math.sin(Date.now() * 0.004);
    }
  });

  if (!scaledPos) return null;

  return (
    <group position={scaledPos}>
      <mesh ref={meshRef}>
        <boxGeometry args={[0.012, 0.003, 0.012]} />
        <meshPhongMaterial
          color={isColliding ? "#c0392b" : color}
          emissive={isColliding ? "#7a1a10" : color}
          emissiveIntensity={isColliding ? 0.5 : 0.18}
        />
      </mesh>

      {isColliding && (
        <mesh ref={glowRef}>
          <sphereGeometry args={[0.045, 10, 10]} />
          <meshBasicMaterial color="#c0392b" transparent opacity={0.15} depthWrite={false} />
        </mesh>
      )}

      {selected && (
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.022, 0.0015, 6, 20]} />
          <meshBasicMaterial color="#c9a03a" />
        </mesh>
      )}

      <pointLight
        color={isColliding ? "#c0392b" : color}
        intensity={isColliding ? 0.35 : 0.08}
        distance={0.22}
      />
    </group>
  );
}

// ─── Collision Zone ──────────────────────────────────────────────────────────

function CollisionZone({ posA, posB }) {
  const ref = useRef();
  const mid = useMemo(() => {
    if (!posA || !posB) return null;
    return [
      ((posA.x + posB.x) / 2) * SCALE,
      ((posA.y + posB.y) / 2) * SCALE,
      ((posA.z + posB.z) / 2) * SCALE,
    ];
  }, [posA, posB]);

  useFrame(() => {
    if (ref.current)
      ref.current.material.opacity = 0.06 + 0.05 * Math.sin(Date.now() * 0.0024);
  });

  if (!mid) return null;
  return (
    <mesh ref={ref} position={mid}>
      <sphereGeometry args={[0.06, 10, 10]} />
      <meshBasicMaterial color="#c0392b" transparent opacity={0.09} depthWrite={false} />
    </mesh>
  );
}

// ─── Scene ───────────────────────────────────────────────────────────────────

function Scene({ simResult, streamFrame, selectedCollision }) {
  const satellites   = simResult?.orbit_paths ? Object.entries(simResult.orbit_paths) : [];
  const activeColls  = streamFrame?.active_collisions || [];
  const positions    = streamFrame?.positions || {};

  const isSatColliding = (id) => activeColls.some((k) => k.includes(id));

  const selectedPair = useMemo(() => {
    if (!selectedCollision || !streamFrame) return null;
    return {
      posA: positions[selectedCollision.satellite_a],
      posB: positions[selectedCollision.satellite_b],
    };
  }, [selectedCollision, streamFrame, positions]);

  return (
    <>
      {/* ── Lighting ──
          Strong ambient so Earth is always visible,
          directional from "sun" side, soft fill from dark side */}
      <ambientLight intensity={0.55} color="#a8c8e8" />
      <directionalLight
        position={[5, 2, 4]}
        intensity={1.6}
        color="#fff8ee"
      />
      <pointLight position={[-6, -2, -3]} intensity={0.12} color="#1a3860" />

      {/* Stars */}
      <Stars radius={80} depth={60} count={5500} factor={2.5} saturation={0.05} fade />

      {/* Earth */}
      <Earth />

      {/* Orbit paths */}
      {satellites.map(([id, pts]) => (
        <OrbitPath
          key={id}
          points={pts}
          color={isSatColliding(id) ? "#7a3a1a" : "#3d7ab5"}
        />
      ))}

      {/* Satellites */}
      {satellites.map(([id]) => (
        <SatelliteMesh
          key={id}
          position={positions[id]}
          color="#4a9abe"
          isColliding={isSatColliding(id)}
          selected={
            selectedCollision &&
            (selectedCollision.satellite_a === id || selectedCollision.satellite_b === id)
          }
        />
      ))}

      {/* Collision zone */}
      {selectedPair && (
        <CollisionZone posA={selectedPair.posA} posB={selectedPair.posB} />
      )}

      <OrbitControls
        enableDamping
        dampingFactor={0.06}
        rotateSpeed={0.45}
        zoomSpeed={0.75}
        minDistance={1.4}
        maxDistance={18}
      />
    </>
  );
}

// ─── Main ─────────────────────────────────────────────────────────────────────

export default function OrbitalView({ simResult, streamFrame, selectedCollision }) {
  const simTime = streamFrame?.t;
  const h = simTime ? Math.floor(simTime / 3600) : 0;
  const m = simTime ? Math.floor((simTime % 3600) / 60) : 0;
  const s = simTime ? Math.floor(simTime % 60) : 0;
  const timeStr = `T+${String(h).padStart(2,"0")}:${String(m).padStart(2,"0")}:${String(s).padStart(2,"0")}`;

  const activeColls = streamFrame?.active_collisions || [];
  const satCount    = simResult ? Object.keys(simResult.orbit_paths || {}).length : 0;

  return (
    <div className="orbital-view">
      <Canvas
        className="orbital-canvas"
        camera={{ position: [0, 2.2, 3.8], fov: 58, near: 0.01, far: 200 }}
        gl={{ antialias: true, alpha: false }}
        style={{ background: "#03070f" }}
      >
        <Scene
          simResult={simResult}
          streamFrame={streamFrame}
          selectedCollision={selectedCollision}
        />
      </Canvas>

      {/* HUD top-left */}
      <div className="orbital-hud">
        <div className="hud-badge">
          <span className="hud-dot hud-dot--blue" />
          <span>{satCount > 0 ? `${satCount} Satellites` : "Awaiting simulation"}</span>
        </div>
        {activeColls.length > 0 && (
          <div className="hud-badge hud-badge--danger">
            <span className="hud-dot hud-dot--red" />
            <span>{activeColls.length} Active Risk{activeColls.length !== 1 ? "s" : ""}</span>
          </div>
        )}
      </div>

      {/* Clock */}
      {simResult && <div className="orbital-time">{timeStr}</div>}

      {/* Legend */}
      <div className="orbital-legend">
        <div className="legend-item">
          <div className="legend-swatch" style={{ background: "#3d7ab5" }} />
          <span>Orbit</span>
        </div>
        <div className="legend-item">
          <div className="legend-swatch" style={{ background: "#7a3a1a" }} />
          <span>Risk</span>
        </div>
        <div className="legend-item">
          <div className="legend-swatch" style={{ background: "#c0392b", borderRadius: "50%" }} />
          <span>Collision</span>
        </div>
      </div>
    </div>
  );
}
