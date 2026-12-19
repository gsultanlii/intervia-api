import { Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import Verify from "./pages/Verify.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Cvs from "./pages/Cvs.jsx";
import NewInterview from "./pages/NewInterview.jsx";
import InterviewDetail from "./pages/InterviewDetail.jsx";
import Profile from "./pages/Profile.jsx";
import ComingSoon from "./pages/ComingSoon.jsx";
import Layout from "./components/Layout.jsx";
import { getToken } from "./api.js";

function Private({ children }) {
  return getToken() ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/verify" element={<Verify />} />
      <Route element={<Private><Layout /></Private>}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/cvs" element={<Cvs />} />
        <Route path="/interviews/new" element={<NewInterview />} />
        <Route path="/interviews/:id" element={<InterviewDetail />} />
        <Route path="/profile" element={<Profile />} />
        <Route
          path="/hr/positions"
          element={<ComingSoon title="Job positions">Create job positions and define interview questions (FR-13).</ComingSoon>}
        />
        <Route
          path="/hr/candidates"
          element={<ComingSoon title="Candidates">Review shared candidate profiles and results (FR-14, FR-15).</ComingSoon>}
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}