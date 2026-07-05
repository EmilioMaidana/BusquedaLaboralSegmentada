import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type MatchListItem } from "../api";

export default function QueuePage() {
  const [matches, setMatches] = useState<MatchListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listMatches("pending_review")
      .then(setMatches)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="error">Error: {error}</p>;
  if (matches === null) return <p>Cargando...</p>;
  if (matches.length === 0) return <p>No hay matches pendientes de revisión.</p>;

  return (
    <table className="matches-table">
      <thead>
        <tr>
          <th>Título</th>
          <th>Empresa</th>
          <th>Ubicación</th>
          <th>Modalidad</th>
          <th>Fit</th>
          <th>Idioma</th>
          <th>Perfil sugerido</th>
        </tr>
      </thead>
      <tbody>
        {matches.map((m) => (
          <tr key={m.id}>
            <td>
              <Link to={`/matches/${m.id}`}>{m.job_title}</Link>
            </td>
            <td>{m.company_name}</td>
            <td>{m.location ?? "—"}</td>
            <td>{m.remote_type}</td>
            <td>{m.llm_fit_score ?? "—"}</td>
            <td>{m.language ?? "—"}</td>
            <td>{m.profile_name}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
