import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, transcribeAudio } from "../api.js";
import VoiceRecorder from "../components/VoiceRecorder.jsx";

const canSpeak = typeof window !== "undefined" && "speechSynthesis" in window;

function speak(text) {
  if (!canSpeak) return;
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = "en-US";
  utter.rate = 0.95;
  window.speechSynthesis.speak(utter);
}

function Scores({ fb }) {
  const items = [
    ["Relevance", fb.relevance],
    ["Structure", fb.structure],
    ["Clarity", fb.clarity],
  ];
  return (
    <div className="scores">
      {items.map(([label, value]) => (
        <div key={label} className="score">
          <span className="muted">{label}</span>
          <strong>{value}/10</strong>
        </div>
      ))}
    </div>
  );
}

function SharePanel({ interview, onChange }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function toggle() {
    setError("");
    setBusy(true);
    try {
      const updated = await api(`/api/v1/interviews/${interview.id}/share`, {
        method: interview.sharedWithHr ? "DELETE" : "PUT",
      });
      onChange(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel">
      <strong>Share with the HR professional</strong>
      <p className="muted">
        {interview.sharedWithHr
          ? "The HR professional who created this position can see your answers and feedback, and can score them. You can stop sharing at any time."
          : "This interview comes from an HR job position. If you share it, the HR professional who created the position can see your answers and feedback. Nothing is shared until you click the button."}
      </p>
      {error && <div className="error">{error}</div>}
      <button className={interview.sharedWithHr ? "ghost" : ""} onClick={toggle} disabled={busy}>
        {busy ? "Please wait..." : interview.sharedWithHr ? "Stop sharing" : "Share with HR"}
      </button>
    </div>
  );
}

function QuestionCard({ index, question, answer, onSubmit }) {
  const [text, setText] = useState(answer?.text || "");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const fb = answer?.feedback;

  async function submit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await onSubmit(question.id, text);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="qcard">
      <div className="qhead">
        <span className="qnum">{index + 1}</span>
        <p>{question.text}</p>
        {canSpeak && (
          <button
            type="button"
            className="ghost listen"
            onClick={() => speak(question.text)}
            title="Read the question aloud"
          >
            🔊 Listen
          </button>
        )}
      </div>
      <form onSubmit={submit}>
        <textarea
          rows="4"
          placeholder="Type your answer (at least 10 characters)..."
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <VoiceRecorder
          transcribe={transcribeAudio}
          onTranscript={(t) => setText((prev) => (prev.trim() ? `${prev.trim()} ${t}` : t))}
          disabled={loading}
        />
        {error && <div className="error">{error}</div>}
        <button disabled={loading || text.trim().length < 10}>
          {loading ? "Evaluating..." : fb ? "Submit again" : "Submit answer"}
        </button>
      </form>
      {fb && (
        <div className="feedback">
          <Scores fb={fb} />
          {fb.summary && <p>{fb.summary}</p>}
          {fb.strengths?.length > 0 && (
            <>
              <h4>Strengths</h4>
              <ul>{fb.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul>
            </>
          )}
          {fb.improvements?.length > 0 && (
            <>
              <h4>To improve</h4>
              <ul>{fb.improvements.map((s, i) => <li key={i}>{s}</li>)}</ul>
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default function InterviewDetail() {
  const { id } = useParams();
  const [interview, setInterview] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [error, setError] = useState("");

  async function loadInterview() {
    const data = await api(`/api/v1/interviews/${id}`);
    setInterview(data);
  }

  useEffect(() => {
    loadInterview().catch((e) => setError(e.message));
    api(`/api/v1/interviews/${id}/questions`)
      .then((d) => setQuestions(Array.isArray(d) ? d : d?.items || []))
      .catch((e) => setError(e.message));
    api(`/api/v1/interviews/${id}/answers`)
      .then((d) => {
        const map = {};
        (Array.isArray(d) ? d : []).forEach((a) => (map[a.questionId] = a));
        setAnswers(map);
      })
      .catch((e) => setError(e.message));
    return () => {
      if (canSpeak) window.speechSynthesis.cancel();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function submitAnswer(questionId, text) {
    const saved = await api(`/api/v1/interviews/${id}/questions/${questionId}/answer`, {
      method: "POST",
      body: { text },
    });
    setAnswers((prev) => ({ ...prev, [questionId]: saved }));
    loadInterview().catch(() => {});
  }

  const answered = Object.keys(answers).length;

  return (
    <div>
      <Link to="/" className="muted">← Back to dashboard</Link>
      <div className="row">
        <h2>{interview?.jobTitle || "Interview"}</h2>
        {interview?.score != null && <span className="badge">Overall score: {interview.score}/100</span>}
      </div>
      {error && <div className="error">{error}</div>}
      {interview?.jobPositionId && <SharePanel interview={interview} onChange={setInterview} />}
      <p className="muted">
        {answered} of {questions.length} questions answered
      </p>
      {questions.length === 0 && <p className="muted">No questions yet.</p>}
      <div className="qlist">
        {questions.map((q, i) => (
          <QuestionCard
            key={`${q.id}-${answers[q.id]?.id || 0}`}
            index={i}
            question={q}
            answer={answers[q.id]}
            onSubmit={submitAnswer}
          />
        ))}
      </div>
    </div>
  );
}