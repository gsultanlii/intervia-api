import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import Spinner from "../components/Spinner.jsx";

export default function HrCandidates() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/v1/hr/candidates")
      .then(setItems)
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <h2>Candidates</h2>
      <p className="muted">Interviews that candidates chose to share with you.</p>
      {error && <div className="error">{error}</div>}
      {items === null && !error && <Spinner />}
      {items?.length === 0 && <p className="muted">Nothing has been shared with you yet.</p>}
      <div className="list">
        {items?.map((c) => (
          <div key={c.interviewId} className="item">
            <strong>
              {c.candidateName} <span className="muted">· {c.jobTitle}</span>
            </strong>
            <span>
              <span className="muted">
                {c.score !== null && c.score !== undefined ? `AI score ${c.score}/100` : c.status}
                {c.evaluated ? " · evaluated" : ""}
              </span>{" "}
              <Link to={`/hr/candidates/${c.interviewId}`}>
                <button className="ghost" type="button">
                  {c.evaluated ? "View" : "Review"}
                </button>
              </Link>
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}