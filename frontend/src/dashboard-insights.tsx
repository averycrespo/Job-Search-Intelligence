import "vite/modulepreload-polyfill";
import { createRoot } from "react-dom/client";
import { DashboardInsights } from "./DashboardInsights";
import type { DashboardInsightsData } from "./DashboardInsights";
import { LearningPlan } from "./LearningPlan";
import type { LearningPlanData } from "./LearningPlan";

const container = document.getElementById("dashboard-insights");
const payload = document.getElementById("dashboard-insights-data");

if (container && payload?.textContent) {
  const data = JSON.parse(payload.textContent) as DashboardInsightsData & {
    learningPlan: LearningPlanData | null;
  };

  createRoot(container).render(<DashboardInsights data={data} />);

  const learningPlanContainer = document.getElementById("learning-plan-content");
  if (learningPlanContainer && data.learningPlan) {
    createRoot(learningPlanContainer).render(
      <LearningPlan plan={data.learningPlan} />,
    );
  }
}