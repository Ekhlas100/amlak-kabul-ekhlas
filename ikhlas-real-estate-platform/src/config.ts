const configuredApiUrl = process.env.EXPO_PUBLIC_API_BASE_URL?.trim();

export const API_BASE_URL = configuredApiUrl?.replace(/\/+$/, "") ?? "";
export const USD_TO_AFN = Number(process.env.EXPO_PUBLIC_USD_TO_AFN ?? "70");
export const OFFICIAL_CONTACTS = [
  "0093787475816",
  "0093788342180",
  "0093785644100",
] as const;

export function apiUrl(path: string): string {
  if (!API_BASE_URL) {
    throw new Error(
      "Set EXPO_PUBLIC_API_BASE_URL to the reachable API server URL before using the app.",
    );
  }
  return `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
}
