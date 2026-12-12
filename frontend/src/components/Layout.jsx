import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { clearToken } from "../api.js";

export default function Layout() {
  const nav = useNavigate();
  return (
    <div className="page">
      <header>
        <strong className="logo">Intervia</strong>
        <nav>
          <NavLink to="/" end>Interviews</NavLink>
          <NavLink to="/cvs">My CVs</NavLink>
          <NavLink to="/interviews/new">New interview</NavLink>
        </nav>
        <button className="ghost" onClick={() => { clearToken(); nav("/login"); }}>
          Log out
        </button>
      </header>
      <Outlet />
    </div>
  );
}