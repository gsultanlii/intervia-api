export default function ComingSoon({ title, children }) {
  return (
    <div>
      <h2>{title}</h2>
      <div className="panel">
        <p>{children || "This section is coming soon."}</p>
        <p className="muted">It will be connected as soon as the backend endpoints are ready.</p>
      </div>
    </div>
  );
}