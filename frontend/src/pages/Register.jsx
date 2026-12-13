import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, setToken, pickToken } from "../api.js";

export default function Register() {
  const nav = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "candidate" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api("/api/v1/auth/register", { method: "POST", body: form });
      const data = await api("/api/v1/auth/login", {
        method: "POST",
        body: { email: form.email, password: form.password },
      });
      const token = pickToken(data);
      if (!token) throw new Error("Token not found.");
      setToken(token);
      nav(form.role === "hr" ? "/hr/positions" : "/");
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
        <p className="hero-title">Practice makes confident.</p>
        <ul>
          <li>Upload your CV and a job description</li>
          <li>Answer by text, get scored instantly</li>
          <li>HR teams can create their own positions</li>
        </ul>
      </aside>
      <main className="auth-main">
        <form className="card" onSubmit={submit}>
          <h2>Create your account</h2>
          <label>Name</label>
          <input value={form.name} onChange={set("name")} required />
          <label>Email</label>
          <input type="email" value={form.email} onChange={set("email")} required />
          <label>Password (min. 8 characters)</label>
          <input type="password" minLength={8} value={form.password} onChange={set("password")} required />
          <label>I am a</label>
          <select value={form.role} onChange={set("role")}>
            <option value="candidate">Candidate</option>
            <option value="hr">HR professional</option>
          </select>
          {error && <div className="error">{error}</div>}
          <button disabled={loading}>{loading ? "Please wait..." : "Create account"}</button>
          <p className="muted">Already have an account? <Link to="/login">Log in</Link></p>
        </form>
      </main>
    </div>
  );
}