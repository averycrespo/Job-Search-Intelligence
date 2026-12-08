export type DashboardInsightsData = {
  source: string;
  totalJobs: number;
  coverage: number;

  recommendation: {
    name: string;
    jobCount: number;
    url: string;
    projectedCoverage: number;
  } | null;
};

export function DashboardInsights({ data }: { data: DashboardInsightsData }) {
  const { source, totalJobs, coverage, recommendation } = data;

  return (
    <section aria-labelledby="dashboard-insights-heading">
      <h2 id="dashboard-insights-heading">Dashboard insights</h2>
      <p>
        {source} · {totalJobs} matching {totalJobs === 1 ? "posting" : "postings"}
      </p>
      <p>Skill market coverage: {coverage}%</p>

      {recommendation ? (
        <>
          <h3>Recommended next skill</h3>
          <p><a href={recommendation.url}>{recommendation.name}</a></p>
          <p>Mentioned in {recommendation.jobCount} of {totalJobs} postings.</p>
          <p>Projected coverage if learned: {recommendation.projectedCoverage}%.</p>
        </>
      ) : (
        <p>No skill recommendation for these results.</p>
      )}
    </section>
  );
}
