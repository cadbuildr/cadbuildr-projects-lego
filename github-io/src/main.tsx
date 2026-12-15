import React from "react";
import ReactDOM from "react-dom/client";
import { type KernelDag } from "@cadbuildr/cad-kernel-r3f";
import {
  initializeCadPyodideRuntime,
  runCadPythonCode,
  type PyodideLike,
} from "@cadbuildr/cad-pyodide-runtime";
import {
  CadbuildrProvider,
  CadbuildrViewer,
  type SerializedMeshPayload,
} from "@cadbuildr/sdk-react";

import fortCode from "../examples/fort.py?raw";
import pixelArtCode from "../examples/pixel-art.py?raw";
import singleBrickCode from "../examples/single-brick.py?raw";
import threeBricksRowCode from "../examples/three-bricks-row.py?raw";
import {
  BuiltViewer,
  builtFileUrl,
  loadBuiltManifest,
  loadBuiltMesh,
  type BuiltManifest,
} from "./built";
import { resolveKernelApiBaseUrl } from "./kernelApiEnv";
import { LOCAL_LEGO_URL_SEGMENT, LOCAL_LEGO_WHEEL_FILE } from "./legoLocal";
import {
  FOUNDATION_VERSION,
  FOUNDATION_WHEEL_URL,
  KEYLESS_TOKEN,
  ON_CADBUILDR_SITE,
  keylessFetch,
  siteUrl,
} from "./site";
import "./styles.css";

const DEMO_LOG = "[lego-demo]";

function demoLog(message: string, detail?: Record<string, unknown> | null): void {
  if (detail != null) {
    console.info(DEMO_LOG, message, detail);
  } else {
    console.info(DEMO_LOG, message);
  }
}

function demoWarn(message: string, detail?: unknown): void {
  console.warn(DEMO_LOG, message, detail);
}

function demoError(message: string, detail?: unknown): void {
  console.error(DEMO_LOG, message, detail);
}

function summarizeDag(dag: KernelDag | null): Record<string, unknown> | null {
  if (!dag) {
    return null;
  }
  const dagObj = dag.DAG && typeof dag.DAG === "object" ? (dag.DAG as Record<string, unknown>) : {};
  const ser =
    dag.serializableNodes && typeof dag.serializableNodes === "object"
      ? (dag.serializableNodes as Record<string, unknown>)
      : {};
  return {
    version: dag.version,
    rootNodeId: dag.rootNodeId,
    dagNodeCount: Object.keys(dagObj).length,
    serializableTypeCount: Object.keys(ser).length,
  };
}

/**
 * An example is a file in `examples/`, named after its id. The page runs that
 * source in the browser, and the site workflow builds the same file ahead
 * (see `built.tsx`).
 */
type DemoExample = {
  id: string;
  title: string;
  description: string;
  color: string;
  buildPythonCode: () => string;
};

type LogoPixelArtState = {
  matrix: string[][];
  width: number;
  height: number;
  sourceName: string;
};

const FOUNDATION_IMPORT_PATH =
  (import.meta.env.VITE_FOUNDATION_IMPORT_PATH as string | undefined) ?? "cadbuildr.foundation";
const FOUNDATION_DAG_UTILS_PATH = `${FOUNDATION_IMPORT_PATH}.dag_utils`;

const LEGO_IMPORT_PATH =
  (import.meta.env.VITE_LEGO_IMPORT_PATH as string | undefined) ?? "cadbuildr_projects.lego";
const LEGO_PACKAGE_REQUIREMENT =
  (import.meta.env.VITE_LEGO_PACKAGE_REQUIREMENT as string | undefined) ?? "";

function resolveLegoWheelUrl(): string {
  const fromEnv = (import.meta.env.VITE_LEGO_PACKAGE_WHEEL_URL as string | undefined)?.trim();
  if (fromEnv) {
    return fromEnv;
  }
  if (typeof window === "undefined") {
    return "";
  }
  return siteUrl(`${LOCAL_LEGO_URL_SEGMENT}/${LOCAL_LEGO_WHEEL_FILE}`);
}

const DEFAULT_LOGO_BLOCK_SIZE_STUDS = 2;
const MAX_LOGO_WIDTH = 24;
const MAX_LOGO_HEIGHT = 24;
const MAX_DROP_FILE_SIZE_BYTES = 8 * 1024 * 1024;

/** Foundation / kernel STLs are Z-up; R3F is Y-up — lay the plate on XZ with studs toward +Y. */
const MESH_SCENE_POSITION: [number, number, number] = [100, 0, 100];
const CAD_Z_UP_TO_Y_UP: [number, number, number] = [-Math.PI / 2, 0, 0];

function toPythonLiteral(value: unknown): string {
  if (value === null) {
    return "None";
  }
  if (typeof value === "string") {
    return JSON.stringify(value);
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => toPythonLiteral(item)).join(", ")}]`;
  }
  throw new Error(`Unsupported python literal value: ${typeof value}`);
}

function buildLogoPixelArtPythonCode(data: LogoPixelArtState, blockSizeStuds: number): string {
  return `
from ${FOUNDATION_IMPORT_PATH} import show
from ${LEGO_IMPORT_PATH} import MatrixLegoArt

matrix = ${toPythonLiteral(data.matrix)}

show(
    MatrixLegoArt(
        matrix=matrix,
        block_size_studs=${blockSizeStuds},
    )
)
`.trim();
}

/** Viewer scene background (CADbuildr brand from brand-identity colors). The SDK Viewer
 *  owns the grid/light defaults. */
const SCENE_BG = "#141a1c";

/** Keep the foundation-only cube in the list (STL path) for parity with ``test_kernel_api_stl_http_sanity``. */
const INCLUDE_SANITY_CUBE_EXAMPLE = false;

const SINGLE_BRICK_EXAMPLE: DemoExample = {
  id: "single-brick",
  title: "Single LEGO brick",
  description: "One 2×2 brick — JSON mesh path; repeated bricks reuse cached geometry by kernel hash.",
  color: "#ef4444",
  buildPythonCode: () => singleBrickCode.trim(),
};

/** Three identical plates — small check that kernel JSON has one mesh + many partInstances (see browser console). */
const THREE_BRICKS_ROW_EXAMPLE: DemoExample = {
  id: "three-bricks-row",
  title: "Three bricks (row)",
  description:
    "3× same 2×2 plate — expect one geometry hash in mesh.store, three partInstances; client cache reuses one BufferGeometry.",
  color: "#ef4444",
  buildPythonCode: () => threeBricksRowCode.trim(),
};

/** Same scene as ``py/tests/integration/test_kernel_api_stl_http_sanity.py`` (foundation only, no LEGO package). */
const SANITY_CUBE_EXAMPLE: DemoExample = {
  id: "sanity-cube",
  title: "Sanity cube (foundation only)",
  description: "Part + Extrusion + Square — STL path (matches HTTP sanity test workload).",
  color: "#ec4899",
  buildPythonCode: () => `
from ${FOUNDATION_IMPORT_PATH} import Extrusion, Part, Sketch, Square, show

cube = Part()
sketch = Sketch(cube.xy())
square = Square.from_center_and_side(sketch.origin, 30)
cube.add_operation(Extrusion(square, 30))
cube.paint("pink")
show(cube)
`.trim(),
};

const LEGO_EXAMPLES: DemoExample[] = [
  {
    id: "fort",
    title: "Fortress perimeter",
    description:
      "LegoFort: four bonded walls, alternating white & CADbuildr orange courses (regular-height bricks).",
    color: "#E87724",
    buildPythonCode: () => fortCode.trim(),
  },
  {
    id: "pixel-art",
    title: "Matrix art plate",
    description:
      "MatrixLegoArt: CADbuildr Code banner from Python (compact B/O matrix, brand hex from logo_dark.svg).",
    color: "#E87724",
    buildPythonCode: () => pixelArtCode.trim(),
  },
];

const EXAMPLES: DemoExample[] = [
  SINGLE_BRICK_EXAMPLE,
  THREE_BRICKS_ROW_EXAMPLE,
  ...(INCLUDE_SANITY_CUBE_EXAMPLE ? [SANITY_CUBE_EXAMPLE] : []),
  ...LEGO_EXAMPLES,
];

function buildFoundationCompatibilityScript(foundationImportPath: string): string {
  return `
from importlib import import_module
import sys
import types

foundation = import_module(${JSON.stringify(foundationImportPath)})
_submodules = ("gen", "gen.models", "gen.runtime", "dag_utils", "utils", "helpers", "constants")
for _prefix in ("cad_package", "cadbuildr"):
    legacy_alias = _prefix + ".foundation"
    sys.modules[legacy_alias] = foundation
    _root = sys.modules.get(_prefix)
    if _root is None:
        _root = types.ModuleType(_prefix)
        _root.__path__ = []
        sys.modules[_prefix] = _root
    setattr(_root, "foundation", foundation)
    for _suffix in _submodules:
        try:
            _mod = import_module(${JSON.stringify(foundationImportPath)} + "." + _suffix)
        except ModuleNotFoundError:
            continue
        sys.modules[legacy_alias + "." + _suffix] = _mod
`.trim();
}

/** Pyodide runtime patches `builtins.show`; rebind foundation exports so `from … import show` still captures the DAG. */
function buildFoundationShowRebindScript(foundationImportPath: string): string {
  return `
import builtins
from importlib import import_module

_root = import_module(${JSON.stringify(foundationImportPath)})
_dag_utils = import_module(${JSON.stringify(foundationImportPath)} + ".dag_utils")
_hook = builtins.show
_root.show = _hook
_dag_utils.show = _hook
`.trim();
}

function buildLegoInstallScript(args: {
  packageRequirement: string;
  wheelUrl?: string;
  importPath: string;
}): string {
  return `
import importlib
import micropip

wheel_url = ${JSON.stringify(args.wheelUrl ?? "")}
package_requirement = ${JSON.stringify(args.packageRequirement)}
import_path = ${JSON.stringify(args.importPath)}
install_errors = []

try:
    importlib.import_module(import_path)
    _needs_install = False
except Exception:
    _needs_install = True

if _needs_install and wheel_url:
    try:
        await micropip.install(wheel_url, deps=False)
    except Exception as error:
        install_errors.append(f"wheel install failed: {error}")

if _needs_install and package_requirement:
    try:
        await micropip.install(package_requirement, deps=False)
    except Exception as error:
        install_errors.append(f"package install failed: {error}")

try:
    importlib.import_module(import_path)
except Exception as error:
    message = "\\n".join(install_errors) if install_errors else "No install attempt was made."
    raise RuntimeError(
        "Failed to import LEGO package '" + import_path + "'. "
        + message
        + "\\nLocal dev: run uv build in the Python package directory (parent of github-io/). "
        + "Production: copy the wheel to public/local-lego/ or set VITE_LEGO_PACKAGE_WHEEL_URL."
    ) from error
`.trim();
}

function clamp(value: number, minValue: number, maxValue: number): number {
  return Math.min(maxValue, Math.max(minValue, value));
}

function nearestPaletteColor(r: number, g: number, b: number): string {
  const palette = [
    { name: "bright_red", rgb: [201, 26, 9] as const },
    { name: "bright_orange", rgb: [231, 99, 24] as const },
    { name: "bright_yellow", rgb: [242, 205, 55] as const },
    { name: "bright_green", rgb: [75, 159, 74] as const },
    { name: "bright_blue", rgb: [0, 85, 191] as const },
    { name: "medium_azure", rgb: [54, 174, 191] as const },
    { name: "lavender", rgb: [160, 110, 185] as const },
    { name: "coral", rgb: [255, 109, 119] as const },
    { name: "white", rgb: [244, 244, 244] as const },
    { name: "black", rgb: [17, 17, 17] as const },
    { name: "tan", rgb: [222, 198, 156] as const },
    { name: "light_bluish_gray", rgb: [160, 165, 169] as const },
    { name: "dark_bluish_gray", rgb: [108, 110, 104] as const },
    { name: "reddish_brown", rgb: [88, 42, 18] as const },
  ];

  let best = palette[0];
  let bestDistance = Number.POSITIVE_INFINITY;

  for (const candidate of palette) {
    const [cr, cg, cb] = candidate.rgb;
    const distance = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2;
    if (distance < bestDistance) {
      bestDistance = distance;
      best = candidate;
    }
  }

  return best.name;
}

async function loadDroppedLogo(file: File): Promise<LogoPixelArtState> {
  if (!file.type.startsWith("image/")) {
    throw new Error("Dropped file is not an image.");
  }
  if (file.size > MAX_DROP_FILE_SIZE_BYTES) {
    throw new Error("Image is too large. Please keep it under 8MB.");
  }

  const objectUrl = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error("Unable to decode image."));
      image.src = objectUrl;
    });

    const maxDimension = Math.max(img.width, img.height);
    const scale = maxDimension > 0 ? Math.min(1, MAX_LOGO_WIDTH / maxDimension, MAX_LOGO_HEIGHT / maxDimension) : 1;
    const targetWidth = clamp(Math.round(img.width * scale), 1, MAX_LOGO_WIDTH);
    const targetHeight = clamp(Math.round(img.height * scale), 1, MAX_LOGO_HEIGHT);

    const canvas = document.createElement("canvas");
    canvas.width = targetWidth;
    canvas.height = targetHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      throw new Error("Could not create canvas context.");
    }

    ctx.clearRect(0, 0, targetWidth, targetHeight);
    ctx.drawImage(img, 0, 0, targetWidth, targetHeight);
    const imageData = ctx.getImageData(0, 0, targetWidth, targetHeight).data;

    const matrix: string[][] = [];
    for (let y = 0; y < targetHeight; y += 1) {
      const row: string[] = [];
      for (let x = 0; x < targetWidth; x += 1) {
        const idx = (y * targetWidth + x) * 4;
        const alpha = imageData[idx + 3];
        if (alpha < 40) {
          row.push("white");
          continue;
        }
        row.push(nearestPaletteColor(imageData[idx], imageData[idx + 1], imageData[idx + 2]));
      }
      matrix.push(row);
    }

    return {
      matrix,
      width: targetWidth,
      height: targetHeight,
      sourceName: file.name,
    };
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

function App() {
  const [activeExampleId, setActiveExampleId] = React.useState<string>(EXAMPLES[0].id);
  const [dag, setDag] = React.useState<KernelDag | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [runtimeReady, setRuntimeReady] = React.useState(false);
  const [logoPixelArt, setLogoPixelArt] = React.useState<LogoPixelArtState | null>(null);
  const [isDropTargetActive, setIsDropTargetActive] = React.useState(false);
  const [logoDropError, setLogoDropError] = React.useState<string | null>(null);
  const [logoStudSize, setLogoStudSize] = React.useState<number>(DEFAULT_LOGO_BLOCK_SIZE_STUDS);

  // undefined until the manifest request settles; null when this copy of the site has none.
  const [built, setBuilt] = React.useState<BuiltManifest | null | undefined>(undefined);
  const [builtMesh, setBuiltMesh] = React.useState<{ id: string; mesh: SerializedMeshPayload } | null>(null);
  const [runtimeWanted, setRuntimeWanted] = React.useState(false);

  const pyodideRef = React.useRef<PyodideLike | null>(null);
  const runCounterRef = React.useRef(0);

  const activeExample = React.useMemo(
    () => EXAMPLES.find((example) => example.id === activeExampleId) ?? EXAMPLES[0],
    [activeExampleId]
  );

  // The model built at publish time for what is selected, if there is one.
  const builtEntry = React.useMemo(
    () => (logoPixelArt ? null : (built?.entries.find((entry) => entry.id === activeExample.id) ?? null)),
    [activeExample.id, built, logoPixelArt]
  );

  React.useEffect(() => {
    void loadBuiltManifest().then((manifest) => {
      demoLog("built models", { entries: manifest?.entries.map((entry) => entry.id) ?? null });
      setBuilt(manifest);
    });
  }, []);

  React.useEffect(() => {
    if (!builtEntry) {
      return;
    }
    let cancelled = false;
    setError(null);
    loadBuiltMesh(builtEntry).then(
      (mesh) => {
        if (!cancelled) {
          demoLog("built model: mesh loaded", { id: builtEntry.id, parts: mesh.partInstances?.length });
          setBuiltMesh({ id: builtEntry.id, mesh });
        }
      },
      (meshError) => {
        if (cancelled) {
          return;
        }
        // Run it in the browser instead.
        demoWarn("built model: mesh missing, running the example", meshError);
        setBuilt((manifest) =>
          manifest ? { ...manifest, entries: manifest.entries.filter((entry) => entry.id !== builtEntry.id) } : manifest
        );
      }
    );
    return () => {
      cancelled = true;
    };
  }, [builtEntry]);

  // Python starts the first time something has to be run here, and then stays.
  React.useEffect(() => {
    if (built !== undefined && !builtEntry) {
      setRuntimeWanted(true);
    }
  }, [built, builtEntry]);

  const pythonScript = React.useMemo(() => {
    if (logoPixelArt) {
      return buildLogoPixelArtPythonCode(logoPixelArt, logoStudSize);
    }
    return activeExample.buildPythonCode();
  }, [activeExample, logoPixelArt, logoStudSize]);

  const kernelApiBaseUrl = React.useMemo(() => resolveKernelApiBaseUrl(), []);
  // On its own site the page needs no key. Elsewhere (local dev, another host) give it a
  // publishable SDK key (VITE_CADBUILDR_SDK_KEY_ID) or a session token.
  const providerAuth = React.useMemo(() => {
    const sessionToken = (import.meta.env.VITE_CADBUILDR_SESSION_TOKEN as string | undefined)?.trim();
    const keyId = (import.meta.env.VITE_CADBUILDR_SDK_KEY_ID as string | undefined)?.trim();
    if (sessionToken) return { sessionToken };
    if (keyId && !ON_CADBUILDR_SITE) return { keyId };
    return { sessionToken: KEYLESS_TOKEN, fetchImpl: keylessFetch };
  }, []);

  React.useEffect(() => {
    demoLog("viewer: DAG changed", {
      activeExampleId,
      ...(summarizeDag(dag) ?? {}),
    });
  }, [dag, activeExampleId]);

  React.useEffect(() => {
    if (!runtimeWanted) {
      return;
    }
    let cancelled = false;

    async function bootstrapRuntime() {
      try {
        setError(null);
        demoLog("bootstrap: starting (Pyodide + foundation + LEGO wheel)");

        const pyodide = await initializeCadPyodideRuntime({
          // The runtime installs `<name><version>`; a wheel URL with "*" installs that wheel.
          packages: {
            foundation: "*",
            foundationPackageName: FOUNDATION_WHEEL_URL,
          },
          foundationImportPath: FOUNDATION_IMPORT_PATH,
          foundationDagUtilsPath: FOUNDATION_DAG_UTILS_PATH,
        });
        if (cancelled) {
          return;
        }

        await pyodide.runPythonAsync(buildFoundationCompatibilityScript(FOUNDATION_IMPORT_PATH));
        await pyodide.runPythonAsync(buildFoundationShowRebindScript(FOUNDATION_IMPORT_PATH));
        await pyodide.runPythonAsync(
          buildLegoInstallScript({
            packageRequirement: LEGO_PACKAGE_REQUIREMENT,
            wheelUrl: resolveLegoWheelUrl(),
            importPath: LEGO_IMPORT_PATH,
          })
        );
        if (cancelled) {
          return;
        }

        pyodideRef.current = pyodide;
        setRuntimeReady(true);
        demoLog("bootstrap: ready", {
          legoWheelUrl: resolveLegoWheelUrl(),
          foundation: FOUNDATION_VERSION,
          kernelApiBaseUrl,
        });
      } catch (runtimeError) {
        if (cancelled) {
          return;
        }
        const message = runtimeError instanceof Error ? runtimeError.message : String(runtimeError);
        demoError("bootstrap failed", runtimeError);
        setError(message);
      }
    }

    void bootstrapRuntime();
    return () => {
      cancelled = true;
    };
  }, [runtimeWanted]);

  React.useEffect(() => {
    if (!runtimeReady || !pyodideRef.current || builtEntry) {
      return;
    }

    const runId = ++runCounterRef.current;
    let cancelled = false;

    async function runExample() {
      try {
        setError(null);
        setDag(null);
        demoLog("runExample: executing Python", { runId, activeExampleId, logoPixelArt: !!logoPixelArt });

        const result = await runCadPythonCode(pyodideRef.current as PyodideLike, pythonScript, {
          foundationImportPath: FOUNDATION_IMPORT_PATH,
          foundationDagUtilsPath: FOUNDATION_DAG_UTILS_PATH,
        });

        if (cancelled || runId !== runCounterRef.current) {
          demoLog("runExample: stale run discarded", { runId });
          return;
        }

        const nextDag = (result.dag as KernelDag | null) ?? null;
        demoLog("runExample: DAG captured", summarizeDag(nextDag));
        if (!nextDag) {
          demoWarn("runExample: DAG is null — kernel mesh will not render");
        }
        setDag(nextDag);
      } catch (runError) {
        if (cancelled || runId !== runCounterRef.current) {
          return;
        }
        const message = runError instanceof Error ? runError.message : String(runError);
        demoError("runExample: Python failed", runError);
        setError(message);
      }
    }

    void runExample();

    return () => {
      cancelled = true;
    };
  }, [activeExample.title, activeExampleId, builtEntry, logoPixelArt, pythonScript, runtimeReady]);

  const handleDroppedFiles = React.useCallback(async (files: FileList | null) => {
    const file = files?.[0];
    if (!file) {
      return;
    }
    setLogoDropError(null);
    try {
      const generated = await loadDroppedLogo(file);
      setLogoPixelArt(generated);
      setActiveExampleId("pixel-art");
    } catch (dropError) {
      const message = dropError instanceof Error ? dropError.message : String(dropError);
      setLogoDropError(message);
    }
  }, []);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <header className="sidebar-header">
          <h1>CADbuildr LEGO</h1>
        </header>

        <section className="logo-drop-card">
          <h2>Logo to LEGO pixel art</h2>
          <label
            className={`drop-zone ${isDropTargetActive ? "active" : ""}`}
            onDragOver={(event) => {
              event.preventDefault();
              event.dataTransfer.dropEffect = "copy";
              setIsDropTargetActive(true);
            }}
            onDragLeave={() => setIsDropTargetActive(false)}
            onDrop={(event) => {
              event.preventDefault();
              setIsDropTargetActive(false);
              void handleDroppedFiles(event.dataTransfer.files);
            }}
          >
            <input
              type="file"
              accept="image/*"
              onChange={(event) => {
                void handleDroppedFiles(event.currentTarget.files);
                event.currentTarget.value = "";
              }}
            />
            <span>Drag and drop a logo image here</span>
            <small>or click to upload (auto-reduced to max {MAX_LOGO_WIDTH}x{MAX_LOGO_HEIGHT} studs)</small>
          </label>
          <div className="logo-controls">
            <label>
              Block size (studs)
              <input
                type="range"
                min={1}
                max={4}
                step={1}
                value={logoStudSize}
                onChange={(event) => setLogoStudSize(Number(event.currentTarget.value))}
              />
              <span>{logoStudSize}</span>
            </label>
          </div>
          {logoPixelArt ? (
            <div className="logo-summary">
              <strong>{logoPixelArt.sourceName}</strong>
              <span>
                {logoPixelArt.width} x {logoPixelArt.height} studs
              </span>
              <button
                type="button"
                className="link-button"
                onClick={() => {
                  setLogoPixelArt(null);
                  setLogoDropError(null);
                }}
              >
                Revert to preset examples
              </button>
            </div>
          ) : null}
          {logoDropError ? <p className="drop-error">{logoDropError}</p> : null}
        </section>

        <section className="example-list">
          {EXAMPLES.map((example) => (
            <button
              key={example.id}
              type="button"
              className={`example-button ${example.id === activeExample.id ? "active" : ""}`}
              onClick={() => {
                setActiveExampleId(example.id);
                setLogoPixelArt(null);
              }}
            >
              <span className="example-title">{example.title}</span>
              <span className="example-description">{example.description}</span>
            </button>
          ))}
        </section>
      </aside>

      <main className="canvas-panel">
        {error ? (
          <div className="canvas-overlay-error" role="alert">
            <pre>{error}</pre>
          </div>
        ) : null}
        {builtEntry ? (
          <>
            {builtMesh?.id === builtEntry.id ? (
              <BuiltViewer
                modelKey={builtMesh.id}
                meshPayload={builtMesh.mesh}
                background={SCENE_BG}
                cameraPosition={[220, 140, 220]}
                fov={42}
                meshPosition={MESH_SCENE_POSITION}
                meshRotation={CAD_Z_UP_TO_Y_UP}
              />
            ) : null}
            <nav className="built-downloads" aria-label="Download this model">
              {builtEntry.artifacts.step ? (
                <a href={builtFileUrl(builtEntry.artifacts.step)} download={`${builtEntry.id}-step.zip`}>
                  STEP
                </a>
              ) : null}
              {builtEntry.artifacts.glb ? (
                <a href={builtFileUrl(builtEntry.artifacts.glb)} download={`${builtEntry.id}.glb`}>
                  GLB
                </a>
              ) : null}
            </nav>
          </>
        ) : (
          <CadbuildrProvider
            baseUrl={kernelApiBaseUrl}
            projectKey="lego"
            {...providerAuth}
          >
            <CadbuildrViewer
              dag={dag}
              autoFit
              background={SCENE_BG}
              cameraPosition={[220, 140, 220]}
              fov={42}
              meshPosition={MESH_SCENE_POSITION}
              meshRotation={CAD_Z_UP_TO_Y_UP}
              onRender={(meta) => {
                demoLog("CadbuildrViewer: render ready", meta);
                setError(null);
              }}
              onError={(meshError) => {
                demoError("CadbuildrViewer: render failed", meshError);
                setError(meshError.message);
              }}
            />
          </CadbuildrProvider>
        )}
      </main>
    </div>
  );
}

// Avoid StrictMode here: in dev it double-mounts effects and fires duplicate kernel-api
// renders; prod kernel-api often runs KERNEL_API_WORKERS=1, so overlapping POSTs can 504.
ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(<App />);
