const defaultBackendBaseUrl =
  typeof window === "undefined" ? "" : window.location.origin;

export const apiConfig = {
  backendBaseUrl: (import.meta.env.VITE_BACKEND_BASE_URL ?? defaultBackendBaseUrl).replace(
    /\/$/,
    "",
  ),
};

export function buildBackendUrl(path: string): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${apiConfig.backendBaseUrl}${normalizedPath}`;
}
