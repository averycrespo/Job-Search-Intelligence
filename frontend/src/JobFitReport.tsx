export type JobFitRow = {
    id: number;
    title: string;
    url: string;
    matchedCount: number;
    detectedCount: number;
    missingSkills: { name: string, url: string}[];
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
                <td>
                    {row.missingSkills.length > 0 ? (
                        <ul>
                        {row.missingSkills.map((skill) => (
                            <li key={skill.name}>
                            <a href={skill.url}>{skill.name}</a>
                            </li>
                        ))}
                        </ul>
                    ) : (
                        "None"
                    )}
                    </td>
              </>
            )}
          </tr>
        ))}
      </tbody>
    </table>
  );
}