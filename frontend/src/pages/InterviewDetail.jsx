import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";

export default function InterviewDetail() {
  const { id } = useParams();
  const [interview, setInterview] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/api/v1/interviews/${id}`).then(setInterview).catch((e) => setError(e.message));
    api(`/api/v1/interviews/${id}/questions`)
      .then((d) => setQuestions(Array.isArray(d) ? d : d?.items || []))
      .catch((e) => setError(e.message));
  }, [id]);

  return (
    <div>
      <Link to="/" className="muted">← Back to interviews</Link>
      <h2>{interview?.jobTitle || interview?.job_title || "Interview"}</h2>
      {error && <div className="error">{error}</div>}
      <h3>Interview questions</h3>
      {questions.length === 0 && <p className="muted">No questions yet.</p>}
      <ol className="questions">
        {questions.map((q) => (
          <li key={q.id}>{q.text}</li>
        ))}
      </ol>
      <p className="muted">Answering by text or voice and AI feedback come next.</p>
    </div>
  );
}