export type JobFitRow = {
    id: number;
    title: string;
    url: string;
    matchedCount: number;
    detectedCount: number;
    missingSkills: string[];
};


export function JobFitReport( { rows }: {rows : JobFitRow[] } ) {
    return(
        <table>
            <thead>
                <tr>
                    <th scope="col">Posting</th>
                    <th scope="col">Detected Skills matched</th>
                    <th scope="col">Missing skills</th>
                </tr>
            </thead>
            <tbody>
                {rows.map((row) => (
          <tr key={row.id}>
            <th scope="row">
              <a href={row.url}>{row.title}</a>
            </th>
            {row.detectedCount === 0 ? (
              <td colSpan={2}>No skills detected</td>
            ) : (
              <>
                <td>{row.matchedCount} of {row.detectedCount}</td>
                <td>{row.missingSkills.join(", ") || "None"}</td>
              </>
            )}
          </tr>
        ))}
      </tbody>
    </table>
  );
}