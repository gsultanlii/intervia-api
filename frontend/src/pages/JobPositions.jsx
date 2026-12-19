import { useEffect, useState } from "react";
import { api } from "../api.js";
import Spinner from "../components/Spinner.jsx";

function PositionDetail({ id, onChanged, onError }) {
  const [position, setPosition] = useState(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [newQuestion, setNewQuestion] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () =>
    api(`/api/v1/job-positions/${id}`)
      .then((p) => {
        setPosition(p);
        setTitle(p.title);
        setDescription(p.description);
      })
      .catch((e) => onError(e.message));

  useEffect(() => { load(); }, [id]);

  async function save(e) {
    e.preventDefault();
    onError("");
    if (title.trim().length < 3) return onError("Title must be at least 3 characters.");
    if (description.trim().length < 10) return onError("Description must be at least 10 characters.");
    setBusy(true);
    try {
      await api(`/api/v1/job-positions/${id}`, { method: "PUT", body: { title, description } });
      await load();
      onChanged();
    } catch (err) {
      onError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function addQuestion(e) {
    e.preventDefault();
    onError("");
    if (newQuestion.trim().length < 5) return onError("Question must be at least 5 characters.");
    setBusy(true);
    try {
      await api(`/api/v1/job-positions/${id}/questions`, { method: "POST", body: { text: newQuestion } });
      setNewQuestion("");
      await load();
      onChanged();
    } catch (err) {
      onError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function removeQuestion(questionId) {
    onError("");
    try {
      await api(`/api/v1/job-positions/${id}/questions/${questionId}`, { method: "DELETE" });
      await load();
      onChanged();
    } catch (err) {
      onError(err.message);
    }
  }

  if (!position) return <Spinner />;

  return (
    <div className="panel">
      <form onSubmit={save}>
        <label>Title</label>
        <input value={title} onChange={(e) => setTitle(e.target.value)} />
        <label>Description</label>
        <textarea rows={4} value={description} onChange={(e) => setDescription(e.target.value)} />
        <button disabled={busy}>Save changes</button>
      </form>

      <h3>Interview questions</h3>
      {position.questions.length === 0 && <p className="muted">No questions yet.</p>}
      <div className="list">
        {position.questions.map((q) => (
          <div key={q.id} className="item">
            <span>{q.order}. {q.text}</span>
            <button className="ghost" onClick={() => removeQuestion(q.id)}>Delete</button>
          </div>
        ))}
      </div>

      <form onSubmit={addQuestion}>
        <label>Add a question</label>
        <input
          value={newQuestion}
          onChange={(e) => setNewQuestion(e.target.value)}
          placeholder="Tell me about a project you are proud of."
        />
        <button disabled={busy}>Add question</button>
      </form>
    </div>
  );
}

export default function JobPositions() {
  const [positions, setPositions] = useState(null);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [openId, setOpenId] = useState(null);

  const load = () =>
    api("/api/v1/job-positions")
      .then(setPositions)
      .catch((e) => setError(e.message));

  useEffect(() => { load(); }, []);

  async function create(e) {
    e.preventDefault();
    setError("");
    if (title.trim().length < 3) return setError("Title must be at least 3 characters.");
    if (description.trim().length < 10) return setError("Description must be at least 10 characters.");
    setCreating(true);
    try {
      const created = await api("/api/v1/job-positions", { method: "POST", body: { title, description } });
      setTitle("");
      setDescription("");
      await load();
      setOpenId(created.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  async function remove(id) {
    if (!window.confirm("Delete this job position and its questions?")) return;
    setError("");
    try {
      await api(`/api/v1/job-positions/${id}`, { method: "DELETE" });
      if (openId === id) setOpenId(null);
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h2>Job positions</h2>
      <form className="panel" onSubmit={create}>
        <label>Job title</label>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Junior Web Developer" />
        <label>Job description</label>
        <textarea
          rows={4}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe the role and the requirements."
        />
        <button disabled={creating}>{creating ? "Creating..." : "Create position"}</button>
      </form>

      {error && <div className="error">{error}</div>}
      {positions === null && !error && <Spinner />}
      {positions?.length === 0 && <p className="muted">No job positions yet.</p>}

      <div className="list">
        {positions?.map((p) => (
          <div key={p.id}>
            <div className="item">
              <strong>{p.title} <span className="muted">({p.questionCount} questions)</span></strong>
              <span>
                <button className="ghost" onClick={() => setOpenId(openId === p.id ? null : p.id)}>
                  {openId === p.id ? "Close" : "Manage"}
                </button>
                <button className="ghost" onClick={() => remove(p.id)}>Delete</button>
              </span>
            </div>
            {openId === p.id && <PositionDetail id={p.id} onChanged={load} onError={setError} />}
          </div>
        ))}
      </div>
    </div>
  );
}