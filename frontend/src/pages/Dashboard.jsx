import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";

export default function Dashboard() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/v1/interviews")
      .then((d) => setItems(Array.isArray(d) ? d : d?.items || []))
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <div className="row">
        <h2>Your interviews</h2>
        <Link className="btn" to="/interviews/new">+ New interview</Link>
      </div>
      {error && <div className="error">{error}</div>}
      {items === null && !error && <p className="muted">Loading...</p>}
      {items?.length === 0 && (
        <p className="muted">No interviews yet. Create your first one to start practicing.</p>
      )}
      <div className="list">
        {items?.map((i) => (
          <Link key={i.id} to={`/interviews/${i.id}`} className="item">
            <strong>{i.jobTitle || i.job_title || "Untitled interview"}</strong>
            <span className="muted">
              {i.status || ""} {i.createdAt ? `· ${new Date(i.createdAt).toLocaleDateString()}` : ""}
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}