import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";

export default function NewInterview() {
  const nav = useNavigate();
  const [cvs, setCvs] = useState([]);
  const [positions, setPositions] = useState([]);
  const [source, setSource] = useState("own");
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
    api("/api/v1/open-positions")
      .then((d) => setPositions(Array.isArray(d) ? d : []))
      .catch(() => setPositions([]));
  }, []);

  const position = positions.find((p) => p.id === source);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      let interview;
      if (position) {
        interview = await api(`/api/v1/open-positions/${position.id}/interviews`, {
          method: "POST",
          body: { mode: "text" },
        });
      } else {
        interview = await api("/api/v1/interviews", {
          method: "POST",
          body: { jobTitle, jobDescription },
        });
        await api(`/api/v1/interviews/${interview.id}/questions/generate`, {
          method: "POST",
          body: { cvId, count: Number(count) },
        });
      }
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
      <form className="panel" onSubmit={submit}>
        <label>Start from</label>
        <select value={source} onChange={(e) => setSource(e.target.value)}>
          <option value="own">My own job description (AI questions from my CV)</option>
          {positions.map((p) => (
            <option key={p.id} value={p.id}>
              HR position: {p.title} ({p.questionCount} questions)
            </option>
          ))}
        </select>

        {position ? (
          <>
            <p className="muted">
              The questions for this interview are written by the HR professional. You can share
              your results with them afterwards.
            </p>
            <label>Job description</label>
            <p>{position.description}</p>
          </>
        ) : cvs.length === 0 ? (
          <p className="muted">
            You need a CV first. <Link to="/cvs">Upload one here</Link>, or choose an HR position
            above.
          </p>
        ) : (
          <>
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
            <textarea
              rows="8"
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              required
            />
            <label>Number of questions (3-10)</label>
            <input
              type="number"
              min="3"
              max="10"
              value={count}
              onChange={(e) => setCount(e.target.value)}
            />
          </>
        )}

        {error && <div className="error">{error}</div>}
        {(position || cvs.length > 0) && (
          <button disabled={loading}>
            {loading
              ? position
                ? "Creating..."
                : "Generating questions..."
              : position
              ? "Start interview"
              : "Create and generate questions"}
          </button>
        )}
      </form>
    </div>
  );
}