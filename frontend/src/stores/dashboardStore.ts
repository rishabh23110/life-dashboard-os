import { create } from "zustand";
import type { DashboardOverview, IntegrationStatus } from "@/types";

interface DashboardState {
  overview: DashboardOverview | null;
  integrationStatus: IntegrationStatus | null;
  theme: "dark" | "light";
  sidebarCollapsed: boolean;
  setOverview: (data: DashboardOverview) => void;
  setIntegrationStatus: (data: IntegrationStatus) => void;
  toggleTheme: () => void;
  toggleSidebar: () => void;
}

export const useDashboardStore = create<DashboardState>((set, get) => ({
  overview: null,
  integrationStatus: null,
  theme: (localStorage.getItem("theme") as "dark" | "light") ?? "dark",
  sidebarCollapsed: false,
  setOverview: (data) => set({ overview: data }),
  setIntegrationStatus: (data) => set({ integrationStatus: data }),
  toggleTheme: () => {
    const next = get().theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", next);
    document.documentElement.classList.toggle("dark", next === "dark");
    set({ theme: next });
  },
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
}));
