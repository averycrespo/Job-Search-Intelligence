import "vite/modulepreload-polyfill";
import { createRoot } from "react-dom/client";
import { DashboardInsights } from "./DashboardInsights";
import type { DashboardInsightsData } from "./DashboardInsights";

const container = document.getElementById("dashboard-insights");
const payload = document.getElementById("dashboard-insights-data");

if (container && payload?.textContent) {
  const data = JSON.parse(payload.textContent) as DashboardInsightsData;
  createRoot(container).render(<DashboardInsights data={data} />);
}