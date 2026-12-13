import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, clearToken } from "../api.js";
import Spinner from "../components/Spinner.jsx";

const ROLES = { candidate: "Candidate", hr: "HR professional", user: "User" };

export default function Profile() {
  const nav = useNavigate();
  const [me, setMe] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/v1/auth/me").then(setMe).catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <h2>Profile</h2>
      {error && <div className="error">{error}</div>}
      {!me && !error && <Spinner />}
      {me && (
        <div className="panel">
          <div className="profile-head">
            <span className="avatar big">{me.name?.[0]?.toUpperCase()}</span>
            <div>
              <strong>{me.name}</strong>
              <div className="muted">{ROLES[me.role] || me.role}</div>
            </div>
          </div>
          <label>Account ID</label>
          <div className="muted">{me.id}</div>
          <button onClick={() => { clearToken(); nav("/login"); }}>Log out</button>
        </div>
      )}
    </div>
  );
}