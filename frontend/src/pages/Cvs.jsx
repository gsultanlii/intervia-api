import { useEffect, useState } from "react";
import { api } from "../api.js";
import Spinner from "../components/Spinner.jsx";

export default function Cvs() {
  const [cvs, setCvs] = useState(null);
  const [file, setFile] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const load = () =>
    api("/api/v1/cvs")
      .then((d) => setCvs(Array.isArray(d) ? d : d?.items || []))
      .catch((e) => setError(e.message));

  useEffect(() => { load(); }, []);

  async function upload(e) {
    e.preventDefault();
    if (!file) return;
    setError("");
    setLoading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      await api("/api/v1/cvs", { method: "POST", form });
      setFile(null);
      e.target.reset();
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function remove(id) {
    if (!window.confirm("Delete this CV?")) return;
    try {
      await api(`/api/v1/cvs/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h2>My CVs</h2>
      <form className="panel" onSubmit={upload}>
        <label>Upload a CV (PDF)</label>
        <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0])} />
        <button disabled={!file || loading}>{loading ? "Uploading..." : "Upload"}</button>
      </form>
      {error && <div className="error">{error}</div>}
      {cvs === null && !error && <Spinner />}
      {cvs?.length === 0 && <p className="muted">No CVs uploaded yet.</p>}
      <div className="list">
        {cvs?.map((c) => (
          <div key={c.id} className="item">
            <strong>{c.filename || c.fileName || c.name || `CV ${c.id}`}</strong>
            <button className="ghost" onClick={() => remove(c.id)}>Delete</button>
          </div>
        ))}
      </div>
    </div>
  );
}