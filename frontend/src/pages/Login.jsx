import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, setToken, pickToken } from "../api.js";

export default function Login() {
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await api("/api/v1/auth/login", {
        method: "POST",
        body: { email, password },
      });
      const token = pickToken(data);
      if (!token) throw new Error("Token not found.");
      setToken(token);
      nav(data?.user?.role === "hr" ? "/hr/positions" : "/");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-split">
      <aside className="auth-hero">
        <h1>Intervia</h1>
        <p className="hero-title">Walk into your interview with confidence.</p>
        <ul>
          <li>Questions tailored to your CV and the job</li>
          <li>Instant AI feedback on every answer</li>
          <li>Track your progress over time</li>
        </ul>
      </aside>
      <main className="auth-main">
        <form className="card" onSubmit={submit}>
          <h2>Welcome back</h2>
          <p className="muted">Log in to continue practicing.</p>
          <label>Email</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          {error && <div className="error">{error}</div>}
          <button disabled={loading}>{loading ? "Please wait..." : "Log in"}</button>
          <p className="muted">Don't have an account? <Link to="/register">Sign up</Link></p>
        </form>
      </main>
    </div>
  );
}