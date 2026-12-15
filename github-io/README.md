# LEGO demo site

The site of this project, live at
<https://cadbuildr--cadbuildr-projects-lego.cadbuildr.io>.

It runs the `cadbuildr_projects.lego` Python package in the browser (Pyodide),
sends the resulting model to the CADbuildr kernel API and shows the meshes
with `@cadbuildr/sdk-react`.

## What is on the page

- **Single LEGO brick** (shown first): one 2×2 brick.
- An example gallery: a row of bricks, `LegoFort`, `MatrixLegoArt`, a skyline.
- Drop an image on the page to turn it into LEGO pixel art, with the Python
  that builds it.

## Run it locally

```bash
# 1) the wheel the page installs (from the repository root)
uv build --wheel

# 2) the site
cd github-io
npm install
npm run dev
```

Open <http://localhost:3007>. In dev, Vite serves the wheel from `../dist/`.

The kernel API answers the project's own site without a key. From any other
origin the viewer needs `VITE_CADBUILDR_SDK_KEY_ID` (a key that lists that
origin) or `VITE_CADBUILDR_SESSION_TOKEN`; without one the Python still runs
and the page says the mesh request was refused.

The page asks for `local-lego/cadbuildr_projects_lego-<version>-py3-none-any.whl`.
The name is in `src/legoLocal.ts`: change it when the package version in
`pyproject.toml` changes. The build stops if the wheel is missing.

## How it is published

`.github/workflows/site.yml` builds the wheel and the site on every push to
`main` and pushes `github-io/dist` to the `gh-pages` branch. `pyproject.toml`
names that branch in `[tool.cadbuildr.project.site]`, and the CADbuildr site
host publishes it.

The build uses relative URLs (`base: "./"`), so the same files work at a
domain root and under a path.

## Settings

All optional, as `VITE_*` variables at build time (see `.env.example`).

| Variable | Default | What it does |
|---|---|---|
| `VITE_FOUNDATION_VERSION` | `0.4.2` | Foundation release the page installs. |
| `VITE_FOUNDATION_WHEEL_URL` | hosted wasm build of that version | Another Foundation wheel for Pyodide. |
| `VITE_LEGO_PACKAGE_WHEEL_URL` | `local-lego/<wheel>` next to the page | Where the LEGO wheel is. |
| `VITE_CADBUILDR_SDK_KEY_ID` | none | Publishable SDK key, for a host other than the project's own site. |
| `VITE_CADBUILDR_SESSION_TOKEN` | none | A ready session token (local checks). |
| `VITE_KERNEL_API_BASE_URL` | `https://kernel-api.cadbuildr.com` | Another kernel API (it must allow the page's origin). |
| `VITE_APP_BASE_PATH` | `./` | Base path of the built site. |

Foundation 0.4 and later have a compiled core, so PyPI has no wheel a browser
can install. The page installs the wasm build of the same release instead.
