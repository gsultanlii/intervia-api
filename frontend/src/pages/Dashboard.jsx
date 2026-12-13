import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import Spinner from "../components/Spinner.jsx";

const STATUS = {
  ready: "Not started",
  in_progress: "In progress",
  completed: "Completed",
};

function Stat({ label, value }) {
  return (
    <div className="stat">
      <span className="muted">{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function Chart({ items }) {
  if (items.length === 0) {
    return <p className="muted">Answer questions in an interview to see your progress here.</p>;
  }
  return (
    <div className="chart">
      {items.map((i) => (
        <div key={i.id} className="bar-col" title={`${i.jobTitle}: ${i.score}/100`}>
          <span className="bar-value">{i.score}</span>
          <div className="bar" style={{ height: `${Math.max(i.score, 4)}%` }} />
          <span className="bar-label">{new Date(i.createdAt).toLocaleDateString()}</span>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  const load = () =>
    api("/api/v1/interviews")
      .then((d) => setItems(Array.isArray(d) ? d : d?.items || []))
      .catch((e) => setError(e.message));

  useEffect(() => { load(); }, []);

  async function remove(e, id) {
    e.preventDefault();
    if (!window.confirm("Delete this interview?")) return;
    try {
      await api(`/api/v1/interviews/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  const list = items || [];
  const scored = list.filter((i) => i.score != null);
  const avg = scored.length ? Math.round(scored.reduce((s, i) => s + i.score, 0) / scored.length) : "-";
  const best = scored.length ? Math.max(...scored.map((i) => i.score)) : "-";
  const completed = list.filter((i) => i.status === "completed").length;
  const chartItems = [...scored]
    .sort((a, b) => new Date(a.createdAt) - new Date(b.createdAt))
    .slice(-8);
  const history = [...list].sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));

  return (
    <div>
      <div className="row">
        <h2>Dashboard</h2>
        <Link className="btn" to="/interviews/new">+ New interview</Link>
      </div>
      {error && <div className="error">{error}</div>}
      {items === null && !error && <Spinner />}

      {items !== null && (
        <>
          <div className="stats">
            <Stat label="Interviews" value={list.length} />
            <Stat label="Completed" value={completed} />
            <Stat label="Average score" value={avg === "-" ? "-" : `${avg}/100`} />
            <Stat label="Best score" value={best === "-" ? "-" : `${best}/100`} />
          </div>

          <h3>Score progress</h3>
          <div className="panel wide"><Chart items={chartItems} /></div>

          <h3>Interview history</h3>
          {history.length === 0 && (
            <p className="muted">No interviews yet. Create your first one to start practicing.</p>
          )}
          <div className="list">
            {history.map((i) => (
              <Link key={i.id} to={`/interviews/${i.id}`} className="item">
                <div className="item-main">
                  <strong>{i.jobTitle || "Untitled interview"}</strong>
                  <span className="muted">
                    {i.createdAt ? new Date(i.createdAt).toLocaleDateString() : ""}
                  </span>
                </div>
                <div className="item-side">
                  <span className={`status ${i.status}`}>{STATUS[i.status] || i.status}</span>
                  {i.score != null && <span className="badge">{i.score}/100</span>}
                  <button className="ghost danger" onClick={(e) => remove(e, i.id)}>Delete</button>
                </div>
              </Link>
            ))}
          </div>
        </>
      )}
    </div>
  );
}