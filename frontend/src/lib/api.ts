import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import { useAuthStore } from "@/stores/authStore";

const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
  withCredentials: true,
});

// Attach bearer token
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let isRefreshing = false;
let refreshQueue: Array<(token: string) => void> = [];

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

    if (error.response?.status === 401 && !original._retry) {
      if (isRefreshing) {
        return new Promise((resolve) => {
          refreshQueue.push((token) => {
            original.headers.Authorization = `Bearer ${token}`;
            resolve(api(original));
          });
        });
      }

      original._retry = true;
      isRefreshing = true;

      try {
        const { data } = await axios.post<{ access_token: string }>("/api/v1/auth/refresh", {}, { withCredentials: true });
        useAuthStore.getState().setAccessToken(data.access_token);
        refreshQueue.forEach((cb) => cb(data.access_token));
        refreshQueue = [];
        original.headers.Authorization = `Bearer ${data.access_token}`;
        return api(original);
      } catch {
        useAuthStore.getState().logout();
        window.location.href = "/login";
        return Promise.reject(error);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

export default api;

// Typed API helpers
export const authApi = {
  register: (data: { email: string; username: string; full_name: string; password: string }) =>
    api.post("/auth/register", data),
  login: (data: { email: string; password: string }) =>
    api.post<{ access_token: string; expires_in: number }>("/auth/login", data),
  logout: () => api.post("/auth/logout"),
  me: () => api.get("/auth/me"),
  verifyEmail: (token: string) => api.post("/auth/verify-email", { token }),
};

export const dashboardApi = {
  overview: () => api.get("/dashboard/overview"),
  scores: (period = "weekly", limit = 12) => api.get(`/dashboard/scores?period=${period}&limit=${limit}`),
  insights: (period?: string) => api.get(`/dashboard/insights${period ? `?period=${period}` : ""}`),
  githubMetrics: (start?: string, end?: string) =>
    api.get(`/dashboard/metrics/github${start ? `?start=${start}&end=${end}` : ""}`),
  leetcodeMetrics: () => api.get("/dashboard/metrics/leetcode"),
  financeMetrics: (year?: number, month?: number) =>
    api.get(`/dashboard/metrics/finance${year ? `?year=${year}&month=${month}` : ""}`),
  fitnessMetrics: () => api.get("/dashboard/metrics/fitness"),
  calendarMetrics: () => api.get("/dashboard/metrics/calendar"),
  addExpense: (data: unknown) => api.post("/dashboard/expenses", data),
  addFitness: (data: unknown) => api.post("/dashboard/fitness", data),
  completeOnboarding: (data: unknown) => api.post("/dashboard/onboarding", data),
};

export const integrationsApi = {
  status: () => api.get("/integrations/status"),
  googleConnect: () => api.get("/integrations/google/connect"),
  githubConnect: () => api.get("/integrations/github/connect"),
  leetcodeConnect: (username: string) => api.post(`/integrations/leetcode/connect?username=${username}`),
  uploadExpenseCsv: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post("/integrations/expenses/csv-upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  disconnect: (provider: string) => api.delete(`/integrations/${provider}/disconnect`),
};

export const chatApi = {
  send: (message: string, context_days = 30) => api.post("/chat/message", { message, context_days }),
};

export const reportsApi = {
  list: () => api.get("/reports/"),
  generate: (report_type = "weekly") => api.post(`/reports/generate?report_type=${report_type}`),
  download: (reportId: string) => api.get(`/reports/${reportId}/download`, { responseType: "blob" }),
};
