import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { api, clearToken } from "../api.js";

export default function Layout() {
  const nav = useNavigate();
  const [me, setMe] = useState(null);

  useEffect(() => {
    api("/api/v1/auth/me")
      .then(setMe)
      .catch(() => {
        clearToken();
        nav("/login");
      });
  }, [nav]);

  const isHr = me?.role === "hr";

  return (
    <div className="page">
      <header>
        <strong className="logo">Intervia</strong>
        <nav>
          {isHr ? (
            <>
              <NavLink to="/hr/positions">Job positions</NavLink>
              <NavLink to="/hr/candidates">Candidates</NavLink>
            </>
          ) : (
            <>
              <NavLink to="/" end>Dashboard</NavLink>
              <NavLink to="/cvs">My CVs</NavLink>
              <NavLink to="/interviews/new">New interview</NavLink>
            </>
          )}
        </nav>
        <div className="header-right">
          <NavLink to="/profile" className="user-chip">
            <span className="avatar">{me?.name?.[0]?.toUpperCase() || "?"}</span>
            <span className="user-name">{me?.name || "Profile"}</span>
          </NavLink>
          <button className="ghost" onClick={() => { clearToken(); nav("/login"); }}>
            Log out
          </button>
        </div>
      </header>
      <Outlet />
    </div>
  );
}