import type {
  DashboardSnapshot,
  FusedObject,
  OperationalSummary,
  SensorHealth,
  SensorInfo,
} from "../types";

const API_BASE = "/api/v1";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    throw new Error(`API error: ${response.status} ${response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  getDashboard(signal?: AbortSignal): Promise<DashboardSnapshot> {
    return fetchJson<DashboardSnapshot>("/dashboard", { signal });
  },

  getOperationalSummary(signal?: AbortSignal): Promise<OperationalSummary> {
    return fetchJson<OperationalSummary>("/analysis/summary", { signal });
  },

  getObjects(signal?: AbortSignal): Promise<FusedObject[]> {
    return fetchJson<FusedObject[]>("/objects", { signal });
  },

  getSensors(signal?: AbortSignal): Promise<SensorInfo[]> {
    return fetchJson<SensorInfo[]>("/sensors", { signal });
  },

  getSensorHealth(signal?: AbortSignal): Promise<SensorHealth[]> {
    return fetchJson<SensorHealth[]>("/sensors/health", { signal });
  },

  resetSimulation(): Promise<{ status: string }> {
    return fetchJson<{ status: string }>("/simulation/reset", { method: "POST" });
  },
};
