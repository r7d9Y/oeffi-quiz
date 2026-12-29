import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
/** Day and commit, shown under the sources. */
function version() {
  try {
    return execFileSync("git", ["log", "-1", "--date=format:%d.%m.%Y", "--format=%cd (%h)"], { encoding: "utf8" }).trim();
  } catch {
    return "";
  }
}
/** Writes dist/sw.js with the names of all files of this build. */
const serviceWorker = () => ({
  name: "service-worker",
  apply: "build",
  enforce: "post",
  generateBundle(_, bundle) {
    const files = Object.values(bundle).filter(({ fileName }) => fileName.startsWith("assets/"));
    const later = files.filter((file) => file.type === "chunk" && !file.isEntry).map((file) => file.fileName);
    const core = files.map((file) => file.fileName).filter((name) => !later.includes(name));
    const icons = ["manifest.webmanifest", "favicon.png", "icon-192.png", "icon-512.png", "icon-maskable.png", "apple-touch-icon.png"];
    const list = (names) => JSON.stringify(names.sort());
    this.emitFile({
      type: "asset",
      fileName: "sw.js",
      source: readFileSync(new URL("./src/sw.js", import.meta.url), "utf8")
        .replace("__CORE__", list([...core, ...icons])).replace("__MAPS__", list(later)),
    });
  },
});
export default defineConfig({
  plugins: [vue(), serviceWorker()],
  base: "./",
  define: { __VERSION__: JSON.stringify(version()) },
  json: { stringify: true }, // browsers read the large maps faster this way
});
