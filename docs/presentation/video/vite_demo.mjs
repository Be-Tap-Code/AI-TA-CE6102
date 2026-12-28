// Demo frontend for the video: the normal frontend/ app on :5180, /api proxied to the demo backend on :8100.
//   node docs/presentation/video/vite_demo.mjs        (needs `npm ci` in frontend/ first)
// Same plugins as frontend/vite.config.js; loaded from frontend/node_modules so nothing is installed here.
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../../frontend");
const req = createRequire(path.join(FRONTEND, "package.json"));
const load = async (name) => import(pathToFileURL(req.resolve(name)).href);

const { createServer } = await load("vite");
const react = (await load("@vitejs/plugin-react")).default;
const tailwindcss = (await load("@tailwindcss/vite")).default;

const server = await createServer({
  root: FRONTEND,
  configFile: false,
  plugins: [react(), tailwindcss()],
  server: { port: 5180, strictPort: true, proxy: { "/api": "http://127.0.0.1:8100" } },
});
await server.listen();
server.printUrls();
