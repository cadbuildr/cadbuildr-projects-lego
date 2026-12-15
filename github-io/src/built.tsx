/**
 * The models built when the site was published.
 *
 * The site workflow runs `cadbuildr artifact build` on `examples/*.py` and
 * ships the result in `cadbuildr/`: a `manifest.json` and, per example, the
 * mesh, a GLB, the STEP files and a thumbnail. The page draws that mesh
 * straight away. Python and the kernel are only started for a model that was
 * not built ahead (a dropped logo, or a site served without `cadbuildr/`).
 */
import React from "react";
import { Bounds, OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { MeshGroup, type SerializedMeshPayload } from "@cadbuildr/sdk-react";

import { siteUrl } from "./site";

type BuiltFile = { url: string; bytes: number };

export type BuiltEntry = {
  id: string;
  title: string;
  artifacts: { mesh: BuiltFile; glb?: BuiltFile; step?: BuiltFile; thumbnail?: BuiltFile };
};

export type BuiltManifest = { version: number; entries: BuiltEntry[] };

const manifestUrl = (): string => siteUrl("cadbuildr/manifest.json");

/** A file of the manifest: its `url` is relative to the manifest. */
export function builtFileUrl(file: BuiltFile): string {
  return new URL(file.url, manifestUrl()).href;
}

/** The manifest, or null when this copy of the site has none (local dev). */
export async function loadBuiltManifest(): Promise<BuiltManifest | null> {
  try {
    const response = await fetch(manifestUrl());
    if (!response.ok) return null;
    const manifest = (await response.json()) as BuiltManifest;
    return manifest.version === 1 && Array.isArray(manifest.entries) ? manifest : null;
  } catch {
    return null;
  }
}

/** The mesh of one entry, in the shape kernel-api answers (`MeshGroup` draws both). */
export async function loadBuiltMesh(entry: BuiltEntry): Promise<SerializedMeshPayload> {
  const response = await fetch(builtFileUrl(entry.artifacts.mesh));
  if (!response.ok) throw new Error(`${entry.artifacts.mesh.url}: HTTP ${response.status}`);
  return (await response.json()) as SerializedMeshPayload;
}

type BuiltViewerProps = {
  /** Changes when another model is shown, so the camera frames it again. */
  modelKey: string;
  meshPayload: SerializedMeshPayload;
  background: string;
  cameraPosition: [number, number, number];
  fov: number;
  meshPosition: [number, number, number];
  meshRotation: [number, number, number];
};

/** The scene of the SDK's `CadbuildrViewer`, drawing a mesh that is already here. */
export function BuiltViewer({
  modelKey,
  meshPayload,
  background,
  cameraPosition,
  fov,
  meshPosition,
  meshRotation,
}: BuiltViewerProps): React.ReactElement {
  return (
    // Millimetres: a far plane of 1000 (the default) would cut a plate that is 40 cm wide.
    <Canvas camera={{ position: cameraPosition, fov, near: 1, far: 20000 }}>
      <color attach="background" args={[background]} />
      <ambientLight intensity={0.85} />
      <hemisphereLight intensity={0.32} color="#f4e8dc" groundColor="#2a2110" />
      <directionalLight intensity={1.05} position={[20, 40, 25]} color="#fff5eb" />
      <gridHelper args={[320, 32, "#3a4252", "#272d39"]} position={meshPosition} />
      <axesHelper args={[25]} position={meshPosition} />
      {/* <Bounds> frames its children once, on mount. The margin leaves room for a
          part seen from a corner, which is wider than its longest side. */}
      <Bounds key={modelKey} fit observe margin={1.7}>
        <MeshGroup meshPayload={meshPayload} position={meshPosition} rotation={meshRotation} />
      </Bounds>
      <OrbitControls makeDefault target={meshPosition} />
    </Canvas>
  );
}
