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
      nav("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-wrap">
      <form className="card" onSubmit={submit}>
        <h1>Intervia</h1>
        <p className="muted">Walk into your interview with confidence</p>
        <label>Email</label>
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <label>Password</label>
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        {error && <div className="error">{error}</div>}
        <button disabled={loading}>{loading ? "Please wait..." : "Log in"}</button>
        <p className="muted">Don't have an account? <Link to="/register">Sign up</Link></p>
      </form>
    </div>
  );
}