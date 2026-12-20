import { useEffect, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { api, setToken, pickToken } from "../api.js";

const COOLDOWN = 60;

export default function Verify() {
  const nav = useNavigate();
  const location = useLocation();
  const email = location.state?.email || sessionStorage.getItem("pendingEmail") || "";
  const sent = location.state?.sent ?? false;

  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState(
    sent
      ? "We sent a 6-digit code to your email."
      : "Enter the code we sent to your email, or request a new one."
  );
  const [loading, setLoading] = useState(false);
  const [seconds, setSeconds] = useState(sent ? COOLDOWN : 0);

  useEffect(() => {
    if (seconds <= 0) return;
    const t = setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [seconds]);

  if (!email) return <Navigate to="/register" replace />;

  async function submit(e) {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const data = await api("/api/v1/auth/verify", { method: "POST", body: { email, code } });
      const token = pickToken(data);
      if (!token) throw new Error("Token not found.");
      setToken(token);
      sessionStorage.removeItem("pendingEmail");
      nav(data.user?.role === "hr" ? "/hr/positions" : "/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function resend() {
    setError("");
    setInfo("");
    try {
      await api("/api/v1/auth/resend", { method: "POST", body: { email } });
      setInfo("A new code has been sent.");
      setCode("");
      setSeconds(COOLDOWN);
    } catch (err) {
      setError(err.message);
      const m = err.message.match(/(\d+)/);
      if (err.code === "RESEND_TOO_SOON" && m) setSeconds(Number(m[1]));
    }
  }

  return (
    <div className="auth-split">
      <aside className="auth-hero">
        <h1>Intervia</h1>
        <p className="hero-title">Practice makes confident.</p>
        <ul>
          <li>Upload your CV and a job description</li>
          <li>Answer by text, get scored instantly</li>
          <li>HR teams can create their own positions</li>
        </ul>
      </aside>
      <main className="auth-main">
        <form className="card" onSubmit={submit}>
          <h2>Verify your email</h2>
          <p className="muted">Code for <strong>{email}</strong></p>
          <label>6-digit code</label>
          <input
            className="code-input"
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={6}
            placeholder="000000"
            autoFocus
            required
          />
          {info && <div className="notice">{info}</div>}
          {error && <div className="error">{error}</div>}
          <button disabled={loading || code.length !== 6}>
            {loading ? "Please wait..." : "Verify"}
          </button>
          <p className="muted">
            Did not get it?{" "}
            <button type="button" className="link-btn" onClick={resend} disabled={seconds > 0}>
              {seconds > 0 ? `Resend code in ${seconds}s` : "Resend code"}
            </button>
          </p>
          <p className="muted"><Link to="/register">Use a different email</Link></p>
        </form>
      </main>
    </div>
  );
}
