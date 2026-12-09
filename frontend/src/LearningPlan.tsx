export type LearningPlanData = {
    skills: [string, string];
    postingCount: number;
    totalPostings: number;
    mostCommon: {
        skills: [string, string];
        postingCount: number;
    };
};


export function LearningPlan({ plan }: { plan: LearningPlanData }) {
    const { skills, postingCount, totalPostings, mostCommon } = plan;
    const extraPostings = postingCount - mostCommon.postingCount;

    return (
        <>
            <p>
                Counts showing how many matching postings mention at least one skill in the pair.
            </p>

            <div className="learning-plan-comparison">
                <div>
                    <h4>Recommended Pair</h4>
                    <p>{skills.join(" + ")}</p>
                    <p><strong>{postingCount} of {totalPostings}</strong> postings </p>
                    <meter
                        aria-label="Postings mentioning a skill in the recommended pair"
                        min={0}
                        max={totalPostings}
                        value={postingCount}
                    />
                </div>

                <div>
                    <h4>Two most common missing skills</h4>
                    <p>{mostCommon.skills.join(" + ")}</p>
                    <p><strong>{mostCommon.postingCount} of {totalPostings}</strong> postings</p>
                    <meter
                        aria-label="Postings mentioning either of the two most common missing skills"
                        min={0}
                        max={totalPostings}
                        value={mostCommon.postingCount}
                    />
                </div>
            </div>

            <p>
                {extraPostings > 0
                    ? `The recommended pair appears in ${extraPostings} more ${
                        extraPostings === 1 ? "posting" : "postings"
                        }.`
                    : "Both pairs reach the same number of postings."}
            </p>
        </>
    );
}