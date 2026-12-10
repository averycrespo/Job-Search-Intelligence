import "vite/modulepreload-polyfill";
import { createRoot } from "react-dom/client";
import { DashboardInsights } from "./DashboardInsights";
import type { DashboardInsightsData } from "./DashboardInsights";
import { LearningPlan } from "./LearningPlan";
import type { LearningPlanData } from "./LearningPlan";
import { JobFitReport } from "./JobFitReport";
import type { JobFitRow } from "./JobFitReport";

const container = document.getElementById("dashboard-insights");
const payload = document.getElementById("dashboard-insights-data");

if (container && payload?.textContent) {
  const data = JSON.parse(payload.textContent) as DashboardInsightsData & {
    learningPlan: LearningPlanData | null;
    jobFitRows: JobFitRow[];
  };

  const jobFitContainer = document.getElementById("job-fit-content");
  if (jobFitContainer && data.jobFitRows.length > 0) {
    createRoot(jobFitContainer).render(
      <JobFitReport rows={data.jobFitRows} />
    );
  }

  createRoot(container).render(<DashboardInsights data={data} />);

  const learningPlanContainer = document.getElementById("learning-plan-content");
  if (learningPlanContainer && data.learningPlan) {
    createRoot(learningPlanContainer).render(
      <LearningPlan plan={data.learningPlan} />,
    );
  }
}