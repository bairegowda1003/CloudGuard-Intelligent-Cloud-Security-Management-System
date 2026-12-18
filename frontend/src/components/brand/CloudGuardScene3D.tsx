import React, { Component, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useReducedMotion } from "motion/react";
import * as THREE from "three";
import { CloudGuardInfrastructure3D } from "@/components/brand/CloudGuardInfrastructure3D";
import { useTheme } from "@/context/ThemeContext";
import { cn } from "@/lib/utils";

interface ThemePalette3D {
  cobalt: string;
  aqua: string;
  chassis: string;
  bezel: string;
  glass: string;
  pedestal: string;
  ring: string;
  coreShell: string;
  shadowOpacity: number;
  ambientIntensity: number;
  keyIntensity: number;
}

const LIGHT_PALETTE: ThemePalette3D = {
  cobalt: "#315CF5",
  aqua: "#20B8C9",
  chassis: "#E8EFF8",
  bezel: "#1E3552",
  glass: "#FFFFFF",
  pedestal: "#D3DFEE",
  ring: "#93B4E8",
  coreShell: "#F4F8FD",
  shadowOpacity: 0.14,
  ambientIntensity: 0.95,
  keyIntensity: 1.45,
};

const DARK_PALETTE: ThemePalette3D = {
  cobalt: "#6685FF",
  aqua: "#35C6D5",
  chassis: "#1E2E47",
  bezel: "#0B1220",
  glass: "#A5C4EE",
  pedestal: "#152238",
  ring: "#6685FF",
  coreShell: "#8FAEE8",
  shadowOpacity: 0.42,
  ambientIntensity: 0.65,
  keyIntensity: 1.75,
};

interface ModuleSpec {
  id: string;
  position: [number, number, number];
  accent: "cobalt" | "aqua";
  phase: number;
}

const DESKTOP_MODULES: ModuleSpec[] = [
  { id: "storage", position: [2.55, 0.28, 0.55], accent: "cobalt", phase: 0.0 },
  { id: "identity", position: [0.65, -0.18, 2.55], accent: "aqua", phase: 1.2 },
  { id: "compute", position: [-2.15, 0.36, 1.35], accent: "cobalt", phase: 2.4 },
  { id: "network", position: [-1.85, -0.22, -1.85], accent: "aqua", phase: 3.6 },
  { id: "policy", position: [1.35, 0.16, -2.25], accent: "cobalt", phase: 4.8 },
];

const MOBILE_MODULES: ModuleSpec[] = [
  { id: "storage", position: [2.35, 0.22, 0.95], accent: "cobalt", phase: 0.0 },
  { id: "identity", position: [-2.15, 0.28, 1.15], accent: "aqua", phase: 2.1 },
  { id: "network", position: [0.0, -0.12, -2.35], accent: "cobalt", phase: 4.2 },
];

// Full Y-axis rotation every 75 seconds (within requested 60-90s window)
const FULL_ROTATION_SPEED = (Math.PI * 2) / 75;

function InfrastructureCluster({
  palette,
  isMobile,
  prefersReducedMotion,
  pointerRef,
}: {
  palette: ThemePalette3D;
  isMobile: boolean;
  prefersReducedMotion: boolean;
  pointerRef: React.MutableRefObject<{ x: number; y: number }>;
}) {
  const clusterRef = useRef<THREE.Group>(null);
  const corePrismRef = useRef<THREE.Mesh>(null);
  const ringInnerRef = useRef<THREE.Mesh>(null);
  const ringOuterRef = useRef<THREE.Mesh>(null);
  const fillLightRef = useRef<THREE.PointLight>(null);
  const packetRefs = useRef<Array<THREE.Mesh | null>>([]);
  const moduleRefs = useRef<Array<THREE.Group | null>>([]);
  const packetProgressRef = useRef<number[]>([0.05, 0.25, 0.45, 0.65, 0.85]);

  const { camera } = useThree();
  const baseCameraPos = useMemo(() => new THREE.Vector3(0, 3.05, 7.9), []);

  const modules = isMobile ? MOBILE_MODULES : DESKTOP_MODULES;

  // Shared memoized geometries (reused across all modules & packets for 8GB RAM efficiency)
  const sharedGeo = useMemo(() => {
    const chassis = new THREE.BoxGeometry(0.76, 0.36, 0.58);
    const bezel = new THREE.BoxGeometry(0.64, 0.2, 0.05);
    const ledBar = new THREE.BoxGeometry(0.44, 0.042, 0.03);
    const topCap = new THREE.BoxGeometry(0.8, 0.05, 0.62);
    const packet = new THREE.OctahedronGeometry(0.062, 0);
    const portNode = new THREE.SphereGeometry(0.055, 10, 10);
    const pedestalBase = new THREE.CylinderGeometry(1.38, 1.54, 0.24, 32);
    const pedestalDeck = new THREE.CylinderGeometry(1.12, 1.24, 0.14, 32);
    const coreShell = new THREE.CylinderGeometry(0.92, 0.64, 1.38, 6);
    const corePrism = new THREE.OctahedronGeometry(0.56, 0);
    const coreCollar = new THREE.TorusGeometry(0.76, 0.032, 10, 48);
    const ringInner = new THREE.TorusGeometry(2.02, 0.015, 8, 72);
    const ringOuter = new THREE.TorusGeometry(3.05, 0.013, 8, 84);
    const shadowPlane = new THREE.PlaneGeometry(10, 10);
    return {
      chassis,
      bezel,
      ledBar,
      topCap,
      packet,
      portNode,
      pedestalBase,
      pedestalDeck,
      coreShell,
      corePrism,
      coreCollar,
      ringInner,
      ringOuter,
      shadowPlane,
    };
  }, []);

  // Shared memoized materials
  const sharedMat = useMemo(() => {
    const chassis = new THREE.MeshStandardMaterial({
      color: palette.chassis,
      metalness: 0.42,
      roughness: 0.32,
    });
    const bezel = new THREE.MeshStandardMaterial({
      color: palette.bezel,
      metalness: 0.55,
      roughness: 0.4,
    });
    const glass = new THREE.MeshStandardMaterial({
      color: palette.glass,
      transparent: true,
      opacity: 0.36,
      metalness: 0.15,
      roughness: 0.12,
    });
    const pedestal = new THREE.MeshStandardMaterial({
      color: palette.pedestal,
      metalness: 0.35,
      roughness: 0.38,
    });
    const coreShell = new THREE.MeshStandardMaterial({
      color: palette.coreShell,
      transparent: true,
      opacity: 0.26,
      metalness: 0.2,
      roughness: 0.14,
      depthWrite: false,
    });
    const cobaltGlow = new THREE.MeshStandardMaterial({
      color: palette.cobalt,
      emissive: palette.cobalt,
      emissiveIntensity: 0.72,
      metalness: 0.3,
      roughness: 0.22,
    });
    const aquaGlow = new THREE.MeshStandardMaterial({
      color: palette.aqua,
      emissive: palette.aqua,
      emissiveIntensity: 0.78,
      metalness: 0.3,
      roughness: 0.22,
    });
    const ringInner = new THREE.MeshStandardMaterial({
      color: palette.ring,
      transparent: true,
      opacity: 0.42,
      metalness: 0.25,
      roughness: 0.25,
    });
    const ringOuter = new THREE.MeshStandardMaterial({
      color: palette.aqua,
      transparent: true,
      opacity: 0.28,
      metalness: 0.25,
      roughness: 0.25,
    });
    const pathwayCobalt = new THREE.MeshStandardMaterial({
      color: palette.cobalt,
      emissive: palette.cobalt,
      emissiveIntensity: 0.35,
      transparent: true,
      opacity: 0.52,
    });
    const pathwayAqua = new THREE.MeshStandardMaterial({
      color: palette.aqua,
      emissive: palette.aqua,
      emissiveIntensity: 0.38,
      transparent: true,
      opacity: 0.55,
    });
    return {
      chassis,
      bezel,
      glass,
      pedestal,
      coreShell,
      cobaltGlow,
      aquaGlow,
      ringInner,
      ringOuter,
      pathwayCobalt,
      pathwayAqua,
    };
  }, [palette]);

  // Network curves & TubeGeometries connecting surrounding modules to central core
  const connections = useMemo(() => {
    return modules.map((mod) => {
      const start = new THREE.Vector3(...mod.position);
      const mid = new THREE.Vector3(
        mod.position[0] * 0.52,
        mod.position[1] * 0.45 - 0.12,
        mod.position[2] * 0.52
      );
      const end = new THREE.Vector3(0, -0.05, 0);
      const curve = new THREE.CatmullRomCurve3([start, mid, end]);
      const tubeGeo = new THREE.TubeGeometry(curve, 20, 0.017, 6, false);
      return {
        id: mod.id,
        accent: mod.accent,
        curve,
        tubeGeo,
      };
    });
  }, [modules]);

  // Clean GPU resource disposal on unmount or theme rebuild
  useEffect(() => {
    return () => {
      Object.values(sharedGeo).forEach((g) => g.dispose());
    };
  }, [sharedGeo]);

  useEffect(() => {
    return () => {
      Object.values(sharedMat).forEach((m) => m.dispose());
    };
  }, [sharedMat]);

  useEffect(() => {
    return () => {
      connections.forEach((c) => c.tubeGeo.dispose());
    };
  }, [connections]);

  useFrame((state, rawDelta) => {
    const delta = Math.min(rawDelta, 0.05);
    const elapsed = state.clock.elapsedTime;

    // Gentle pointer parallax on camera (never alters rotation speed on hover)
    const targetCamX = baseCameraPos.x + pointerRef.current.x * 0.35;
    const targetCamY = baseCameraPos.y + pointerRef.current.y * 0.22;
    camera.position.x = THREE.MathUtils.lerp(camera.position.x, targetCamX, 0.05);
    camera.position.y = THREE.MathUtils.lerp(camera.position.y, targetCamY, 0.05);
    camera.lookAt(0, 0.08, 0);

    if (prefersReducedMotion) return;

    // 1. Slow continuous Y-axis rotation (~75s per revolution) + subtle float
    if (clusterRef.current) {
      clusterRef.current.rotation.y += FULL_ROTATION_SPEED * delta;
      clusterRef.current.position.y = Math.sin(elapsed * 0.55) * 0.075;
    }

    // 2. Central inner core subtle counter-drift
    if (corePrismRef.current) {
      corePrismRef.current.rotation.y -= delta * 0.14;
      corePrismRef.current.position.y = 0.28 + Math.sin(elapsed * 0.9) * 0.035;
    }

    // 3. Independent slower orbital rings
    if (ringInnerRef.current) {
      ringInnerRef.current.rotation.z += delta * 0.04;
    }
    if (ringOuterRef.current) {
      ringOuterRef.current.rotation.z -= delta * 0.025;
    }

    // 4. Gentle breathing float on individual modules
    modules.forEach((mod, idx) => {
      const mRef = moduleRefs.current[idx];
      if (mRef) {
        mRef.position.y = mod.position[1] + Math.sin(elapsed * 0.75 + mod.phase) * 0.05;
      }
    });

    // 5. Smooth data packet movement along CatmullRomCurve3 paths
    connections.forEach((conn, idx) => {
      const pRef = packetRefs.current[idx];
      if (!pRef) return;
      packetProgressRef.current[idx] =
        (packetProgressRef.current[idx] + delta * 0.22) % 1;
      const point = conn.curve.getPointAt(packetProgressRef.current[idx]);
      pRef.position.copy(point);
    });

    // 6. Gentle ambient accent light modulation (restrained, non-flickering)
    if (fillLightRef.current) {
      fillLightRef.current.intensity = 1.15 + Math.sin(elapsed * 0.8) * 0.16;
    }
  });

  return (
    <>
      <ambientLight intensity={palette.ambientIntensity} />
      <directionalLight
        position={[5.5, 8.5, 6.5]}
        intensity={palette.keyIntensity}
        castShadow
        shadow-mapSize-width={512}
        shadow-mapSize-height={512}
        shadow-radius={4}
        shadow-camera-near={1}
        shadow-camera-far={22}
        shadow-camera-left={-5}
        shadow-camera-right={5}
        shadow-camera-top={5}
        shadow-camera-bottom={-5}
        shadow-bias={-0.0005}
      />
      <pointLight
        ref={fillLightRef}
        position={[0, 1.4, 0]}
        color={palette.aqua}
        intensity={1.15}
        distance={7}
      />
      <directionalLight
        position={[-5, 3, -5]}
        intensity={0.45}
        color={palette.cobalt}
      />

      {/* Ground shadow-receiving plane */}
      <mesh
        geometry={sharedGeo.shadowPlane}
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -1.45, 0]}
        receiveShadow
      >
        <shadowMaterial transparent opacity={palette.shadowOpacity} />
      </mesh>

      {/* Main Slowly Rotating Cloud Infrastructure Assembly */}
      <group ref={clusterRef} position={[0, 0, 0]}>
        {/* CENTRAL CYBERSECURITY CORE */}
        <group position={[0, -0.32, 0]}>
          {/* Architectural Pedestal */}
          <mesh
            geometry={sharedGeo.pedestalBase}
            material={sharedMat.pedestal}
            position={[0, -0.42, 0]}
            castShadow
            receiveShadow
          />
          <mesh
            geometry={sharedGeo.pedestalDeck}
            material={sharedMat.bezel}
            position={[0, -0.24, 0]}
            castShadow
            receiveShadow
          />

          {/* Lower Illuminated Core Collar */}
          <mesh
            geometry={sharedGeo.coreCollar}
            material={sharedMat.aquaGlow}
            rotation={[Math.PI / 2, 0, 0]}
            position={[0, -0.14, 0]}
          />

          {/* Layered Translucent Security Prism Shell */}
          <mesh
            geometry={sharedGeo.coreShell}
            material={sharedMat.coreShell}
            position={[0, 0.56, 0]}
          />

          {/* Inner Luminous Cybersecurity Core Crystal */}
          <mesh
            ref={corePrismRef}
            geometry={sharedGeo.corePrism}
            material={sharedMat.cobaltGlow}
            position={[0, 0.28, 0]}
            castShadow
          />

          {/* Upper Precision Collar */}
          <mesh
            geometry={sharedGeo.coreCollar}
            material={sharedMat.chassis}
            rotation={[Math.PI / 2, 0, 0]}
            position={[0, 1.02, 0]}
            scale={[0.85, 0.85, 0.85]}
          />
        </group>

        {/* TRANSPARENT ORBITAL RINGS */}
        <mesh
          ref={ringInnerRef}
          geometry={sharedGeo.ringInner}
          material={sharedMat.ringInner}
          rotation={[Math.PI / 2.35, 0.22, 0]}
        />
        <mesh
          ref={ringOuterRef}
          geometry={sharedGeo.ringOuter}
          material={sharedMat.ringOuter}
          rotation={[Math.PI / 1.9, -0.28, 0.15]}
        />

        {/* SURROUNDING FLOATING 3D SERVER / CLOUD MODULES */}
        {modules.map((mod, idx) => {
          const accentMat =
            mod.accent === "cobalt" ? sharedMat.cobaltGlow : sharedMat.aquaGlow;
          // Orient each module to face inward toward the central core
          const angleY = Math.atan2(mod.position[0], mod.position[2]);

          return (
            <group
              key={mod.id}
              ref={(el) => {
                moduleRefs.current[idx] = el;
              }}
              position={mod.position}
              rotation={[0, angleY, 0]}
            >
              {/* Main Metallic Server Module Body */}
              <mesh
                geometry={sharedGeo.chassis}
                material={sharedMat.chassis}
                castShadow
                receiveShadow
              />
              {/* Translucent Glass Top Plate */}
              <mesh
                geometry={sharedGeo.topCap}
                material={sharedMat.glass}
                position={[0, 0.21, 0]}
              />
              {/* Front Blade Bezel */}
              <mesh
                geometry={sharedGeo.bezel}
                material={sharedMat.bezel}
                position={[0, -0.02, 0.28]}
              />
              {/* Glowing Status Bar */}
              <mesh
                geometry={sharedGeo.ledBar}
                material={accentMat}
                position={[0, 0.02, 0.31]}
              />
              {/* Inner Connection Port Node */}
              <mesh
                geometry={sharedGeo.portNode}
                material={accentMat}
                position={[0, 0, -0.32]}
              />
            </group>
          );
        })}

        {/* GLOWING NETWORK PATHWAYS & TRAVELING DATA PACKETS */}
        {connections.map((conn, idx) => {
          const pathMat =
            conn.accent === "cobalt"
              ? sharedMat.pathwayCobalt
              : sharedMat.pathwayAqua;
          const packetMat =
            conn.accent === "cobalt" ? sharedMat.cobaltGlow : sharedMat.aquaGlow;

          return (
            <React.Fragment key={conn.id}>
              <mesh geometry={conn.tubeGeo} material={pathMat} />
              <mesh
                ref={(el) => {
                  packetRefs.current[idx] = el;
                }}
                geometry={sharedGeo.packet}
                material={packetMat}
                position={conn.curve.getPointAt(packetProgressRef.current[idx])}
              />
            </React.Fragment>
          );
        })}
      </group>
    </>
  );
}

class SceneErrorBoundary extends Component<
  { fallback: React.ReactNode; children: React.ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false };
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) return this.props.fallback;
    return this.props.children;
  }
}

function detectWebGL(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    );
  } catch {
    return false;
  }
}

/**
 * Genuine React Three Fiber + Three.js 3D Cloud Security Infrastructure Scene.
 * Adapts to Light/Dark themes, pauses when tab is hidden, respects
 * prefers-reduced-motion, caps DPR at 1.5, and falls back gracefully if WebGL
 * is unavailable.
 */
export function CloudGuardScene3D({ className }: { className?: string }) {
  const { resolvedTheme } = useTheme();
  const prefersReducedMotion = Boolean(useReducedMotion());
  const palette = resolvedTheme === "dark" ? DARK_PALETTE : LIGHT_PALETTE;

  const [isTabHidden, setIsTabHidden] = useState<boolean>(
    typeof document !== "undefined" ? document.visibilityState === "hidden" : false
  );
  const [isMobile, setIsMobile] = useState<boolean>(
    typeof window !== "undefined" ? window.innerWidth < 640 : false
  );
  const [webglReady] = useState<boolean>(() => detectWebGL());
  const [canvasReady, setCanvasReady] = useState<boolean>(false);
  const pointerRef = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const onVisChange = () => setIsTabHidden(document.visibilityState === "hidden");
    const onResize = () => setIsMobile(window.innerWidth < 640);
    document.addEventListener("visibilitychange", onVisChange);
    window.addEventListener("resize", onResize);
    return () => {
      document.removeEventListener("visibilitychange", onVisChange);
      window.removeEventListener("resize", onResize);
    };
  }, []);

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1);
    pointerRef.current = {
      x: Math.max(-1, Math.min(1, nx)),
      y: Math.max(-1, Math.min(1, ny)),
    };
  };

  const handlePointerLeave = () => {
    pointerRef.current = { x: 0, y: 0 };
  };

  const fallbackVisual = (
    <CloudGuardInfrastructure3D variant="hero" className="w-full" />
  );

  if (!webglReady) {
    return (
      <div className={cn("w-full", className)}>{fallbackVisual}</div>
    );
  }

  const frameloop = isTabHidden
    ? "never"
    : prefersReducedMotion
      ? "demand"
      : "always";

  return (
    <SceneErrorBoundary fallback={fallbackVisual}>
      <div
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
        className={cn(
          "relative mx-auto h-[340px] w-full max-w-[600px] sm:h-[420px] lg:h-[470px]",
          className
        )}
        role="img"
        aria-label="Interactive 3D CloudGuard cybersecurity infrastructure visualization"
      >
        {!canvasReady && (
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 flex items-center justify-center"
          >
            {fallbackVisual}
          </div>
        )}
        <Suspense fallback={null}>
          <Canvas
            shadows
            dpr={isMobile ? [1, 1.25] : [1, 1.5]}
            frameloop={frameloop}
            camera={{ position: [0, 3.05, 7.9], fov: 38, near: 0.1, far: 50 }}
            gl={{
              antialias: true,
              alpha: true,
              powerPreference: "high-performance",
            }}
            onCreated={() => setCanvasReady(true)}
          >
            <InfrastructureCluster
              palette={palette}
              isMobile={isMobile}
              prefersReducedMotion={prefersReducedMotion}
              pointerRef={pointerRef}
            />
          </Canvas>
        </Suspense>
      </div>
    </SceneErrorBoundary>
  );
}
