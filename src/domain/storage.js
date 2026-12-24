const KEY = "transit-quiz:v1";
export function readSaved(storage) {
  try {
    const value = JSON.parse(storage.getItem(KEY));
    return {
      settings:
        value?.version === 1 &&
        value.settings &&
        typeof value.settings === "object"
          ? value.settings
          : {},
      results:
        value?.version === 1 && Array.isArray(value.results)
          ? value.results
              .filter(
                (r) =>
                  r &&
                  typeof r.id === "string" &&
                  Number.isFinite(r.score) &&
                  Number.isFinite(r.total),
              )
              .slice(0, 20)
          : [],
    };
  } catch {
    return { settings: {}, results: [] };
  }
}
export function writeSaved(storage, value) {
  try {
    storage.setItem(KEY, JSON.stringify({ ...value, version: 1 }));
    return true;
  } catch {
    return false;
  }
}
