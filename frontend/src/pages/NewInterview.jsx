import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";

export default function NewInterview() {
  const nav = useNavigate();
  const [cvs, setCvs] = useState([]);
  const [cvId, setCvId] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [count, setCount] = useState(6);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api("/api/v1/cvs")
      .then((d) => {
        const list = Array.isArray(d) ? d : d?.items || [];
        setCvs(list);
        if (list[0]) setCvId(list[0].id);
      })
      .catch((e) => setError(e.message));
  }, []);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const interview = await api("/api/v1/interviews", {
        method: "POST",
        body: { jobTitle, jobDescription },
      });
      await api(`/api/v1/interviews/${interview.id}/questions/generate`, {
        method: "POST",
        body: { cvId, count: Number(count) },
      });
      nav(`/interviews/${interview.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h2>New interview</h2>
      {cvs.length === 0 ? (
        <p className="muted">
          You need a CV first. <Link to="/cvs">Upload one here</Link>.
        </p>
      ) : (
        <form className="panel" onSubmit={submit}>
          <label>CV</label>
          <select value={cvId} onChange={(e) => setCvId(e.target.value)}>
            {cvs.map((c) => (
              <option key={c.id} value={c.id}>
                {c.filename || c.fileName || c.name || `CV ${c.id}`}
              </option>
            ))}
          </select>
          <label>Job title</label>
          <input value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} required />
          <label>Job description</label>
          <textarea rows="8" value={jobDescription} onChange={(e) => setJobDescription(e.target.value)} required />
          <label>Number of questions (3-10)</label>
          <input type="number" min="3" max="10" value={count} onChange={(e) => setCount(e.target.value)} />
          {error && <div className="error">{error}</div>}
          <button disabled={loading}>{loading ? "Generating questions..." : "Create and generate questions"}</button>
        </form>
      )}
      {cvs.length === 0 && error && <div className="error">{error}</div>}
    </div>
  );
}