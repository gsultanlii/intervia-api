import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import Spinner from "../components/Spinner.jsx";

const CRITERIA = [
  ["relevance", "Relevance"],
  ["structure", "Structure"],
  ["clarity", "Clarity"],
  ["communication", "Communication"],
];

export default function HrReview() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [scores, setScores] = useState({ relevance: 3, structure: 3, clarity: 3, communication: 3 });
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api(`/api/v1/hr/shared-interviews/${id}`)
      .then((d) => {
        setData(d);
        if (d.evaluation) {
          const { relevance, structure, clarity, communication } = d.evaluation;
          setScores({ relevance, structure, clarity, communication });
          setComment(d.evaluation.comment || "");
        }
      })
      .catch((e) => setError(e.message));
  }, [id]);

  async function save(e) {
    e.preventDefault();
    setError("");
    setSaved("");
    setSaving(true);
    try {
      const ev = await api(`/api/v1/hr/shared-interviews/${id}/evaluation`, {
        method: "PUT",
        body: { ...scores, comment },
      });
      setData((d) => ({ ...d, evaluation: ev }));
      setSaved(`Evaluation saved. Average: ${ev.average} / 5`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (!data) {
    return (
      <div>
        <p>
          <Link to="/hr/candidates">&larr; Back to candidates</Link>
        </p>
        {error ? <div className="error">{error}</div> : <Spinner />}
      </div>
    );
  }

  const { interview, candidateName, questions, evaluation } = data;

  return (
    <div>
      <p>
        <Link to="/hr/candidates">&larr; Back to candidates</Link>
      </p>
      <h2>
        {candidateName} <span className="muted">· {interview.jobTitle}</span>
      </h2>
      <p className="muted">
        Status: {interview.status}
        {interview.score !== null ? ` · AI score ${interview.score}/100` : ""}
      </p>

      <div className="list">
        {questions.map((q) => (
          <div key={q.id} className="panel">
            <strong>
              {q.position}. {q.text}
            </strong>
            {q.answer ? (
              <>
                <p>{q.answer.text}</p>
                {q.answer.feedback && (
                  <p className="muted">
                    AI feedback: relevance {q.answer.feedback.relevance}/10 · structure{" "}
                    {q.answer.feedback.structure}/10 · clarity {q.answer.feedback.clarity}/10
                    {q.answer.feedback.summary ? ` — ${q.answer.feedback.summary}` : ""}
                  </p>
                )}
              </>
            ) : (
              <p className="muted">Not answered yet.</p>
            )}
          </div>
        ))}
      </div>

      <h3>Your evaluation</h3>
      <form className="panel" onSubmit={save}>
        {CRITERIA.map(([key, label]) => (
          <div key={key}>
            <label>{label} (1-5)</label>
            <select
              value={scores[key]}
              onChange={(e) => setScores({ ...scores, [key]: Number(e.target.value) })}
            >
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </div>
        ))}
        <label>Comment</label>
        <textarea
          rows="3"
          maxLength={1000}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
        />
        {error && <div className="error">{error}</div>}
        {saved && <p>{saved}</p>}
        <button disabled={saving}>{saving ? "Saving..." : evaluation ? "Update evaluation" : "Save evaluation"}</button>
      </form>
    </div>
  );
}