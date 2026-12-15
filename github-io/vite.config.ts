import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

import { LOCAL_LEGO_URL_SEGMENT, LOCAL_LEGO_WHEEL_FILE } from "./src/legoLocal";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** Dev-only: stream the wheel from `../dist/` (run `uv build` in the lego package dir). */
function serveLocalLegoWheelFromDist(): Plugin {
  return {
    name: "serve-local-lego-wheel-from-dist",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const pathname = req.url?.split("?")[0] ?? "";
        const tail = `/${LOCAL_LEGO_URL_SEGMENT}/${LOCAL_LEGO_WHEEL_FILE}`;
        if (!pathname.endsWith(tail)) {
          next();
          return;
        }
        const wheelPath = path.resolve(__dirname, "..", "dist", LOCAL_LEGO_WHEEL_FILE);
        if (!fs.existsSync(wheelPath)) {
          res.statusCode = 404;
          res.setHeader("Content-Type", "text/plain; charset=utf-8");
          res.end(
            `Missing LEGO wheel at ${wheelPath}.\nRun: uv build in the Python package directory (parent of github-io/)`
          );
          return;
        }
        res.setHeader("Content-Type", "application/octet-stream");
        fs.createReadStream(wheelPath).pipe(res);
      });
    },
  };
}

/** Build: stop when the wheel the page will ask for is not in `public/` (a stale name in `src/legoLocal.ts`). */
function requireLegoWheelInPublic(): Plugin {
  return {
    name: "require-lego-wheel-in-public",
    apply: "build",
    buildStart() {
      const wheelPath = path.resolve(__dirname, "public", LOCAL_LEGO_URL_SEGMENT, LOCAL_LEGO_WHEEL_FILE);
      if (!fs.existsSync(wheelPath) && !process.env.VITE_LEGO_PACKAGE_WHEEL_URL) {
        this.error(`Missing ${wheelPath}. Run: npm run sync-lego-wheel (and keep src/legoLocal.ts on the package version).`);
      }
    },
  };
}

export default defineConfig({
  // Relative, so one build is served at a domain root (cadbuildr.io) or under a path (GitHub Pages).
  base: (process.env.VITE_APP_BASE_PATH as string | undefined) ?? "./",
  plugins: [react(), serveLocalLegoWheelFromDist(), requireLegoWheelInPublic()],
  server: {
    host: "0.0.0.0",
    port: 3007,
  },
  build: {
    outDir: "dist",
  },
});
