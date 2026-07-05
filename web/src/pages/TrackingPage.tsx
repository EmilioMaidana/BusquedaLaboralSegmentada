import { useEffect, useState } from "react";
import { api, type ApplicationOut } from "../api";

const STATUSES = ["draft", "approved", "sent", "replied", "interview", "rejected", "ghosted"];

export default function TrackingPage() {
  const [apps, setApps] = useState<ApplicationOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => api.listApplications().then(setApps).catch((e) => setError(e.message));

  useEffect(() => {
    load();
  }, []);

  const changeStatus = async (id: string, status: string) => {
    setError(null);
    try {
      await api.updateApplication(id, { status });
      load();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const saveNotes = async (id: string, notes: string) => {
    setError(null);
    try {
      await api.updateApplication(id, { notes });
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (error) return <p className="error">Error: {error}</p>;
  if (apps === null) return <p>Cargando...</p>;

  return (
    <div className="board">
      {STATUSES.map((status) => {
        const cards = apps.filter((a) => a.status === status);
        return (
          <div className="board-column" key={status}>
            <h3>
              {status} <span className="count">{cards.length}</span>
            </h3>
            {cards.map((a) => (
              <div className="board-card" key={a.id}>
                <strong>{a.job_title}</strong>
                <div className="meta">
                  {a.company_name} · {a.profile_name}
                </div>
                <select value={a.status} onChange={(e) => changeStatus(a.id, e.target.value)}>
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                <textarea
                  placeholder="Notas..."
                  defaultValue={a.notes ?? ""}
                  onBlur={(e) => saveNotes(a.id, e.target.value)}
                />
                {a.follow_up_at && (
                  <div className="follow-up-badge">
                    Follow-up: {new Date(a.follow_up_at).toLocaleDateString()}
                  </div>
                )}
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
}
