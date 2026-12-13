import * as THREE from "three";
import { useRef, useMemo, useState, useEffect } from "react";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { Canvas, useFrame } from "@react-three/fiber";
import { Environment } from "@react-three/drei";
import {
  BallCollider,
  Physics,
  RigidBody,
  CylinderCollider,
  RapierRigidBody,
} from "@react-three/rapier";

const toolkitItems = [
  { label: "Meta", sub: "Business Suite", color: "#0668E1" },
  { label: "Canva", sub: "Design", color: "#00C4CC" },
  { label: "Figma", sub: "UI & Assets", color: "#A259FF" },
  { label: "CapCut", sub: "Video Edit", color: "#111111" },
  { label: "Shopify", sub: "E-Commerce", color: "#95BF47" },
  { label: "GA4", sub: "Analytics", color: "#F9AB00" },
  { label: "Hootsuite", sub: "Scheduling", color: "#143059" },
  { label: "Buffer", sub: "Publishing", color: "#2C4BFF" },
  { label: "Notion", sub: "Workflows", color: "#191919" },
  { label: "Slack", sub: "Comms", color: "#4A154B" },
];

function createToolkitTexture(item: {
  label: string;
  sub: string;
  color: string;
}) {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext("2d")!;

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, 512, 512);

  // Subtle accent ring
  ctx.strokeStyle = item.color;
  ctx.lineWidth = 14;
  ctx.beginPath();
  ctx.arc(256, 256, 170, 0, Math.PI * 2);
  ctx.stroke();

  // Brand badge dot
  ctx.fillStyle = item.color;
  ctx.beginPath();
  ctx.arc(256, 175, 34, 0, Math.PI * 2);
  ctx.fill();

  // Tool name
  ctx.fillStyle = "#111111";
  ctx.font = "bold 54px sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(item.label, 256, 265);

  // Subtitle
  ctx.fillStyle = item.color;
  ctx.font = "600 28px sans-serif";
  ctx.fillText(item.sub, 256, 325);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  return texture;
}

const textures = toolkitItems.map(createToolkitTexture);

const sphereGeometry = new THREE.SphereGeometry(1, 20, 20);

const spheres = [...Array(18)].map((_, index) => ({
  scale: [0.85, 1, 0.9, 1.05, 1][index % 5],
  materialIndex: index % toolkitItems.length,
}));

type SphereProps = {
  vec?: THREE.Vector3;
  scale: number;
  r?: typeof THREE.MathUtils.randFloatSpread;
  material: THREE.MeshStandardMaterial;
  isActive: boolean;
};

function SphereGeo({
  vec = new THREE.Vector3(),
  scale,
  r = THREE.MathUtils.randFloatSpread,
  material,
  isActive,
}: SphereProps) {
  const api = useRef<RapierRigidBody | null>(null);

  useFrame((_state, delta) => {
    if (!isActive || !api.current) return;
    delta = Math.min(0.1, delta);
    const impulse = vec
      .copy(api.current!.translation())
      .normalize()
      .multiply(
        new THREE.Vector3(
          -50 * delta * scale,
          -150 * delta * scale,
          -50 * delta * scale
        )
      );

    api.current?.applyImpulse(impulse, true);
  });

  return (
    <RigidBody
      linearDamping={0.75}
      angularDamping={0.15}
      friction={0.2}
      enabledRotations={[false, false, false]}
      position={[r(14), r(8) - 10, r(8) - 4]}
      ref={api}
      colliders={false}
    >
      <BallCollider args={[scale]} />
      <CylinderCollider
        rotation={[Math.PI / 2, 0, 0]}
        position={[0, 0, 1.2 * scale]}
        args={[0.15 * scale, 0.275 * scale]}
      />
      <mesh
        scale={scale}
        geometry={sphereGeometry}
        material={material}
        rotation={[0, -Math.PI / 2, 0]}
      />
    </RigidBody>
  );
}

type PointerProps = {
  vec?: THREE.Vector3;
  isActive: boolean;
};

function Pointer({ vec = new THREE.Vector3(), isActive }: PointerProps) {
  const ref = useRef<RapierRigidBody>(null);

  useFrame(({ pointer, viewport }) => {
    if (!isActive) return;
    const targetVec = vec.lerp(
      new THREE.Vector3(
        (pointer.x * viewport.width) / 2,
        (pointer.y * viewport.height) / 2,
        0
      ),
      0.2
    );
    ref.current?.setNextKinematicTranslation(targetVec);
  });

  return (
    <RigidBody
      position={[100, 100, 100]}
      type="kinematicPosition"
      colliders={false}
      ref={ref}
    >
      <BallCollider args={[2]} />
    </RigidBody>
  );
}

const TechStack = () => {
  const [isActive, setIsActive] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        setIsActive(entry.isIntersecting);
      },
      { rootMargin: "250px 0px" }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  const materials = useMemo(() => {
    return textures.map(
      (texture) =>
        new THREE.MeshStandardMaterial({
          map: texture,
          emissive: "#ffffff",
          emissiveMap: texture,
          emissiveIntensity: 0.25,
          metalness: 0.25,
          roughness: 0.65,
        })
    );
  }, []);

  useEffect(() => {
    ScrollTrigger.refresh();
  }, []);

  return (
    <div className="techstack" ref={containerRef}>
      <h2 data-parallax-layer="techstack-title" data-parallax-speed="-0.55">
        My Toolkit
      </h2>

      <Canvas
        dpr={[1, 1.5]}
        frameloop={isActive ? "always" : "demand"}
        gl={{
          alpha: true,
          stencil: false,
          depth: false,
          antialias: false,
          powerPreference: "high-performance",
        }}
        camera={{ position: [0, 0, 20], fov: 32.5, near: 1, far: 100 }}
        onCreated={(state) => {
          state.gl.toneMappingExposure = 1.4;
          state.gl.domElement.classList.add("tech-canvas");
        }}
        className="tech-canvas"
      >
        <ambientLight intensity={1.1} />
        <spotLight
          position={[20, 20, 25]}
          penumbra={1}
          angle={0.2}
          color="white"
        />
        <directionalLight position={[0, 5, -4]} intensity={2} />
        <Physics gravity={[0, 0, 0]} paused={!isActive}>
          <Pointer isActive={isActive} />
          {spheres.map((props, i) => (
            <SphereGeo
              key={i}
              scale={props.scale}
              material={materials[props.materialIndex]}
              isActive={isActive}
            />
          ))}
        </Physics>
        <Environment
          files="/models/char_enviorment.hdr"
          environmentIntensity={0.5}
          environmentRotation={[0, 4, 2]}
        />
      </Canvas>
    </div>
  );
};

export default TechStack;
