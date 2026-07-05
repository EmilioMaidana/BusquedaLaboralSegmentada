import { useEffect, useState } from "react";
import { api, type ApplicationOut } from "../api";

export default function ApprovedPage() {
  const [apps, setApps] = useState<ApplicationOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [formfillCommand, setFormfillCommand] = useState<string | null>(null);

  const load = () => api.listApplications("approved").then(setApps).catch((e) => setError(e.message));

  useEffect(() => {
    load();
  }, []);

  const sendEmail = async (id: string) => {
    setError(null);
    setNotice(null);
    try {
      await api.sendEmail(id);
      load();
    } catch (e) {
      setNotice((e as Error).message);
    }
  };

  const openFormfill = async (id: string) => {
    setError(null);
    setNotice(null);
    setFormfillCommand(null);
    try {
      const result = await api.prepareFormfill(id);
      setFormfillCommand(result.command);
    } catch (e) {
      setNotice((e as Error).message);
    }
  };

  if (error) return <p className="error">Error: {error}</p>;
  if (apps === null) return <p>Cargando...</p>;
  if (apps.length === 0) return <p>No hay aplicaciones aprobadas todavía.</p>;

  return (
    <div>
      {notice && <p className="notice">{notice}</p>}
      {formfillCommand && (
        <p className="notice">
          Corré esto en tu terminal local (no en Docker) para abrir el formulario en un navegador
          real y prellenarlo:
          <br />
          <code>{formfillCommand}</code>
        </p>
      )}
      <table className="matches-table">
        <thead>
          <tr>
            <th>Título</th>
            <th>Empresa</th>
            <th>Perfil</th>
            <th>Canal</th>
            <th>Estado</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {apps.map((a) => (
            <tr key={a.id}>
              <td>{a.job_title}</td>
              <td>{a.company_name}</td>
              <td>{a.profile_name}</td>
              <td>{a.channel}</td>
              <td>{a.status}</td>
              <td className="row-actions">
                <button onClick={() => sendEmail(a.id)}>Enviar por email</button>
                <button onClick={() => openFormfill(a.id)}>Abrir y autocompletar</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
