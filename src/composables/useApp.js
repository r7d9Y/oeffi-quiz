import { ref } from "vue";
/* global __VERSION__ */
const HOUR = 3600e3;
/** Whether the server has a newer version than the one that is open. */
export async function isOutdated() {
  try {
    const page = await (await fetch("./", { cache: "no-store" })).text();
    const script = document.querySelector('script[type="module"][src]')?.getAttribute("src");
    return Boolean(script) && page.includes('id="app"') && !page.includes(script);
  } catch {
    return false;
  }
}
/**
 * The installed app: works offline and updates itself.
 * @param mayRestart asked before a new version starts in the background
 */
export function useApp(mayRestart) {
  const canInstall = ref(false);
  let offer = null, updated = false, checked = Date.now();
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    offer = event;
    canInstall.value = true;
  });
  window.addEventListener("appinstalled", () => {
    canInstall.value = false;
    fetchAll();
  });
  async function install() {
    canInstall.value = false;
    await offer?.prompt();
    offer = null;
  }
  // The installed app keeps all maps on the device, a normal visit only those that were opened.
  async function fetchAll() {
    (await navigator.serviceWorker?.ready)?.active?.postMessage("fetch-all");
  }
  if (import.meta.env.PROD && "serviceWorker" in navigator) {
    const { serviceWorker } = navigator, first = !serviceWorker.controller;
    const installed = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
    serviceWorker.register("./sw.js").then(async (registration) => {
      if (installed) fetchAll();
      document.addEventListener("visibilitychange", () => {
        if (document.hidden) {
          if (updated && mayRestart()) location.reload();
        } else if (Date.now() - checked > HOUR) {
          checked = Date.now();
          registration.update().catch(() => {});
        }
      });
    }).catch(() => {});
    let known = !first;
    serviceWorker.addEventListener("controllerchange", () => {
      if (known) updated = true;
      known = true;
      if (installed) fetchAll();
    });
  }
  return { canInstall, install, version: __VERSION__ };
}
