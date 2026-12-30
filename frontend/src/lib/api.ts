"use client";

import axios, { AxiosError } from "axios";

import type {
  AdminAiProviders,
  AdminAuditLog,
  AdminOverview,
  AdminPlaceholder,
  AdminProject,
  AdminProjectDetail,
  AdminScan,
  AdminScanDetail,
  AdminSystem,
  AdminUser,
  AdminUserDetail,
  AiAnalysisOut,
  AiConfigStatus,
  AiModelCatalog,
  AiStatusOut,
  ChatMessage,
  ChatRole,
  ClaimResult,
  FindingOut,
  FindingPreview,
  FullReport,
  PreviewReport,
  ProviderUsageOut,
  ScanJobOut,
  ScanOut,
  ScanPreview,
  ScanProfile,
  TargetOut,
  TokenOut,
  UserOut,
} from "@/lib/types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const TOKEN_KEY = "aegisscan.token";
export const USER_KEY = "aegisscan.user";
export const SESSION_KEY = "aegisscan.session";
export const AUTH_EVENT = "aegisscan:auth";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): UserOut | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as UserOut) : null;
  } catch {
    return null;
  }
}

export function storeAuth(token: string, user: UserOut) {
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function clearAuth() {
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function updateStoredUser(patch: Partial<UserOut>) {
  const user = getStoredUser();
  if (!user) return;
  window.localStorage.setItem(USER_KEY, JSON.stringify({ ...user, ...patch }));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function getSessionId(): string {
  if (typeof window === "undefined") return "";
  let id = window.localStorage.getItem(SESSION_KEY);
  if (!id) {
    id = crypto.randomUUID();
    window.localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

export function clearSessionId() {
  window.localStorage.removeItem(SESSION_KEY);
}

export function apiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = (err as AxiosError<{ detail?: string }>).response?.data?.detail;
    if (detail) return detail;
    return (err as AxiosError).message;
  }
  return err instanceof Error ? err.message : "Unknown error";
}

const client = axios.create({
  baseURL: API_BASE,
  timeout: 120_000,
});

client.interceptors.request.use((config) => {
  if (typeof window === "undefined") return config;
  const token = window.localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  } else {
    const session = window.localStorage.getItem(SESSION_KEY);
    if (session) {
      config.headers["X-Session-Id"] = session;
    }
  }
  return config;
});

export const api = {
  // ---- Auth ----
  async register(payload: {
    email: string;
    password: string;
    name?: string | null;
  }): Promise<TokenOut> {
    const { data } = await client.post<TokenOut>("/api/v1/auth/register", payload);
    return data;
  },
  async login(payload: { email: string; password: string }): Promise<TokenOut> {
    const { data } = await client.post<TokenOut>("/api/v1/auth/login", payload);
    return data;
  },
  async claim(sessionId: string): Promise<ClaimResult> {
    const { data } = await client.post<ClaimResult>("/api/v1/auth/claim", {
      anonymous_session_id: sessionId,
    });
    return data;
  },
  async me(): Promise<UserOut> {
    const { data } = await client.get<UserOut>("/api/v1/auth/me");
    return data;
  },
  async updatePreferences(payload: {
    theme?: string;
    locale?: string;
  }): Promise<UserOut> {
    const { data } = await client.patch<UserOut>("/api/v1/auth/me", payload);
    return data;
  },

  // ---- Chat ----
  async listChatMessages(): Promise<ChatMessage[]> {
    const { data } = await client.get<ChatMessage[]>("/api/v1/chat/messages");
    return data;
  },
  async createChatMessage(payload: {
    role: ChatRole;
    text?: string | null;
    status?: string | null;
    scan_id?: number | null;
  }): Promise<ChatMessage> {
    const { data } = await client.post<ChatMessage>("/api/v1/chat/messages", payload);
    return data;
  },

  // ---- Scans ----
  async createAnonymousScan(payload: {
    url: string;
    profile: ScanProfile;
    anonymous_session_id: string;
    provider?: string;
    model?: string;
    api_key?: string;
  }): Promise<ScanOut> {
    const { data } = await client.post<ScanOut>("/api/v1/scans/anonymous", {
      ...payload,
      authorization_confirmed: true,
    });
    return data;
  },
  async listScans(
    limit = 20,
    owner?: "me",
  ): Promise<ScanPreview[]> {
    const { data } = await client.get<ScanPreview[]>("/api/v1/scans", {
      params: { limit, ...(owner ? { owner } : {}) },
    });
    return data;
  },
  async getScan(scanId: number | string, view: "preview" | "full" = "preview"): Promise<ScanOut | ScanPreview> {
    const { data } = await client.get<ScanOut | ScanPreview>(`/api/v1/scans/${scanId}`, {
      params: { view },
    });
    return data;
  },
  async listFindings(
    scanId: number | string,
    view: "preview" | "full" = "preview",
  ): Promise<FindingOut[] | FindingPreview[]> {
    const { data } = await client.get<FindingOut[] | FindingPreview[]>(
      `/api/v1/scans/${scanId}/findings`,
      { params: { view } },
    );
    return data;
  },
  async getJob(scanId: number | string): Promise<ScanJobOut> {
    const { data } = await client.get<ScanJobOut>(`/api/v1/scans/${scanId}/job`);
    return data;
  },
  async getScanReport(
    scanId: number | string,
    view: "preview" | "full" = "preview",
  ): Promise<PreviewReport | FullReport> {
    const { data } = await client.get<PreviewReport | FullReport>(
      `/api/v1/scans/${scanId}/report`,
      { params: { view } },
    );
    return data;
  },
  async downloadReport(scanId: number | string, format: "json" | "web" | "pdf") {
    const { data } = await client.get(`/api/v1/scans/${scanId}/reports/${format}`, {
      responseType: "blob",
    });
    return data as Blob;
  },

  // ---- Targets ----
  async getTarget(targetId: number | string): Promise<TargetOut> {
    const { data } = await client.get<TargetOut>(`/api/v1/targets/${targetId}`);
    return data;
  },

  // ---- AI ----
  async aiConfig(): Promise<AiConfigStatus> {
    const { data } = await client.get<AiConfigStatus>("/api/v1/ai/status");
    return data;
  },
  async aiModelCatalog(): Promise<AiModelCatalog> {
    const { data } = await client.get<AiModelCatalog>("/api/v1/ai/models");
    return data;
  },
  async scanAiStatus(scanId: number | string): Promise<AiStatusOut> {
    const { data } = await client.get<AiStatusOut>(`/api/v1/scans/${scanId}/ai-status`);
    return data;
  },
  async findingAiAnalysis(
    scanId: number | string,
    findingId: number | string,
  ): Promise<AiAnalysisOut> {
    const { data } = await client.get<AiAnalysisOut>(
      `/api/v1/scans/${scanId}/findings/${findingId}/ai-analysis`,
    );
    return data;
  },
  async aiUsage(): Promise<ProviderUsageOut[]> {
    const { data } = await client.get<ProviderUsageOut[]>("/api/v1/ai/usage");
    return data;
  },
  async listMyKeys(): Promise<string[]> {
    const { data } = await client.get<{ provider: string }[]>("/api/v1/ai/my-keys");
    return data.map((k) => k.provider);
  },
  async saveMyKey(provider: string, apiKey: string): Promise<string[]> {
    const { data } = await client.put<{ provider: string }[]>("/api/v1/ai/my-keys", {
      provider,
      api_key: apiKey,
    });
    return data.map((k) => k.provider);
  },
  async deleteMyKey(provider: string): Promise<string[]> {
    const { data } = await client.delete<{ provider: string }[]>(
      `/api/v1/ai/my-keys/${encodeURIComponent(provider)}`,
    );
    return data.map((k) => k.provider);
  },

  // ---- Admin (SUPER_ADMIN only) ----
  async adminOverview(): Promise<AdminOverview> {
    const { data } = await client.get<AdminOverview>("/api/v1/admin/overview");
    return data;
  },
  async adminUsers(params?: {
    search?: string;
    role?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: AdminUser[]; total: number }> {
    const { data } = await client.get<{ items: AdminUser[]; total: number }>(
      "/api/v1/admin/users",
      { params },
    );
    return data;
  },
  async adminUser(id: number | string): Promise<AdminUserDetail> {
    const { data } = await client.get<AdminUserDetail>(`/api/v1/admin/users/${id}`);
    return data;
  },
  async adminUpdateUser(
    id: number | string,
    patch: { status?: "active" | "suspended"; role?: string },
  ): Promise<AdminUser> {
    const { data } = await client.patch<AdminUser>(`/api/v1/admin/users/${id}`, patch);
    return data;
  },
  async adminForceLogout(id: number | string): Promise<{ ok: boolean }> {
    const { data } = await client.post<{ ok: boolean }>(
      `/api/v1/admin/users/${id}/force-logout`,
    );
    return data;
  },
  async adminProjects(params?: {
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: AdminProject[]; total: number }> {
    const { data } = await client.get<{ items: AdminProject[]; total: number }>(
      "/api/v1/admin/projects",
      { params },
    );
    return data;
  },
  async adminProject(id: number | string): Promise<AdminProjectDetail> {
    const { data } = await client.get<AdminProjectDetail>(
      `/api/v1/admin/projects/${id}`,
    );
    return data;
  },
  async adminScans(params?: {
    status?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: AdminScan[]; total: number }> {
    const { data } = await client.get<{ items: AdminScan[]; total: number }>(
      "/api/v1/admin/scans",
      { params },
    );
    return data;
  },
  async adminScan(id: number | string): Promise<AdminScanDetail> {
    const { data } = await client.get<AdminScanDetail>(`/api/v1/admin/scans/${id}`);
    return data;
  },
  async adminCancelScan(id: number | string): Promise<{ ok: boolean; status: string }> {
    const { data } = await client.post<{ ok: boolean; status: string }>(
      `/api/v1/admin/scans/${id}/cancel`,
    );
    return data;
  },
  async adminAiProviders(): Promise<AdminAiProviders> {
    const { data } = await client.get<AdminAiProviders>("/api/v1/admin/ai-providers");
    return data;
  },
  async adminSchedules(): Promise<AdminPlaceholder> {
    const { data } = await client.get<AdminPlaceholder>("/api/v1/admin/schedules");
    return data;
  },
  async adminNotifications(): Promise<AdminPlaceholder> {
    const { data } = await client.get<AdminPlaceholder>("/api/v1/admin/notifications");
    return data;
  },
  async adminSecurityAbuse(): Promise<AdminPlaceholder> {
    const { data } = await client.get<AdminPlaceholder>(
      "/api/v1/admin/security/abuse",
    );
    return data;
  },
  async adminSystem(): Promise<AdminSystem> {
    const { data } = await client.get<AdminSystem>("/api/v1/admin/system");
    return data;
  },
  async adminAuditLogs(params?: {
    action?: string;
    admin_id?: number;
    limit?: number;
    offset?: number;
  }): Promise<{ items: AdminAuditLog[]; total: number }> {
    const { data } = await client.get<{ items: AdminAuditLog[]; total: number }>(
      "/api/v1/admin/audit-logs",
      { params },
    );
    return data;
  },

  async health(): Promise<boolean> {
    try {
      const { data } = await client.get<{ status: string }>("/api/v1/health");
      return data.status === "ok";
    } catch {
      return false;
    }
  },
};

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
