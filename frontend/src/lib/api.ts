import axios from "axios";
import type {
  Account,
  AnalyticsSummary,
  AuthUrl,
  Creative,
  DashboardResponse,
  GenerateResponse,
  Intelligence,
  OpenRouterModelsResponse,
  Post,
  ProfileSettings,
  PublishResult,
  StrategyResponse,
  TopPost,
  TrendPoint,
  WeeklyReport,
} from "../types";

const http = axios.create({ baseURL: "/" });

export const api = {
  getDashboard: () =>
    http.get<DashboardResponse>("/api/dashboard").then((r) => r.data),

  listPosts: (status?: string) =>
    http
      .get<Post[]>("/api/posts", { params: status ? { status } : {} })
      .then((r) => r.data),

  getPost: (id: number) => http.get<Post>(`/api/posts/${id}`).then((r) => r.data),

  editPost: (id: number, body: { topic?: string; content?: string }) =>
    http.patch<Post>(`/api/posts/${id}`, body).then((r) => r.data),

  schedulePost: (id: number, scheduled_time: string) =>
    http
      .post<Post>(`/api/posts/${id}/schedule`, { scheduled_time })
      .then((r) => r.data),

  unschedulePost: (id: number) =>
    http.post<Post>(`/api/posts/${id}/unschedule`).then((r) => r.data),

  bulkSchedule: (items: { date: string; topic: string }[]) =>
    http
      .post<{ scheduled: number; drafts: number; failed: number; total: number }>(
        "/api/posts/bulk-schedule",
        { items },
      )
      .then((r) => r.data),

  deletePost: (id: number) =>
    http.delete(`/api/posts/${id}`).then((r) => r.data),

  publishNow: (id: number) =>
    http.post<PublishResult>(`/api/posts/${id}/publish`).then((r) => r.data),

  getTrends: () =>
    http.get<{ trends: string[] }>("/api/trends").then((r) => r.data.trends),

  generate: (topic: string, use_critic: boolean) =>
    http
      .post<GenerateResponse>("/api/generate", { topic, use_critic })
      .then((r) => r.data),

  getAnalyticsSummary: () =>
    http.get<AnalyticsSummary>("/api/analytics/summary").then((r) => r.data),

  getAnalyticsTrends: (days = 30) =>
    http
      .get<TrendPoint[]>("/api/analytics/trends", { params: { days } })
      .then((r) => r.data),

  getTopPosts: (metric = "impressions", limit = 10) =>
    http
      .get<TopPost[]>("/api/analytics/top-posts", { params: { metric, limit } })
      .then((r) => r.data),

  getMonitoring: () =>
    http.get<Record<string, unknown>>("/api/analytics/monitoring").then((r) => r.data),

  syncNow: () =>
    http.post<{ ok: boolean }>("/api/analytics/sync-now").then((r) => r.data),

  listAccounts: () => http.get<Account[]>("/api/accounts").then((r) => r.data),

  linkedinAuthorize: () =>
    http.get<AuthUrl>("/api/accounts/linkedin/authorize").then((r) => r.data),

  addAccount: (body: {
    account_name: string;
    platform_user_id: string;
    access_token: string;
  }) => http.post<Account>("/api/accounts", body).then((r) => r.data),

  deleteAccount: (id: number) =>
    http.delete(`/api/accounts/${id}`).then((r) => r.data),

  listCreatives: (postId: number) =>
    http.get<Creative[]>(`/api/posts/${postId}/creatives`).then((r) => r.data),

  generateCreatives: (postId: number, mode: "all" | "images" | "copy" = "all") =>
    http
      .post<Creative[]>(`/api/posts/${postId}/creatives/generate`, null, { params: { mode } })
      .then((r) => r.data),

  selectCreative: (postId: number, creativeId: number) =>
    http
      .post<Creative>(`/api/posts/${postId}/creatives/${creativeId}/select`)
      .then((r) => r.data),

  setCreativeLayout: (creativeId: number, layout: string) =>
    http
      .post<Creative>(`/api/creatives/${creativeId}/layout`, { layout })
      .then((r) => r.data),

  getIntelligence: () =>
    http.get<Intelligence>("/api/intelligence").then((r) => r.data),

  recomputeIntelligence: () =>
    http.post<{ ok: boolean }>("/api/intelligence/recompute").then((r) => r.data),

  getReports: () => http.get<WeeklyReport[]>("/api/reports").then((r) => r.data),

  generateReport: () =>
    http.post<{ ok: boolean; report_id: number }>("/api/reports/generate").then((r) => r.data),

  getStrategy: () => http.get<StrategyResponse>("/api/strategy/playbook").then((r) => r.data),

  refreshStrategy: () =>
    http.post<{ ok: boolean }>("/api/strategy/refresh").then((r) => r.data),

  getOpenRouterModels: () =>
    http.get<OpenRouterModelsResponse>("/api/profile/models").then((r) => r.data),

  getProfileSettings: () =>
    http.get<ProfileSettings>("/api/profile/settings").then((r) => r.data),

  updateProfileSettings: (model: string) =>
    http.put<ProfileSettings>("/api/profile/settings", { model }).then((r) => r.data),
};
