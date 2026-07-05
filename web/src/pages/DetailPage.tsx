import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, type MatchDetail, type ProfileOut } from "../api";

export default function DetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [match, setMatch] = useState<MatchDetail | null>(null);
  const [profiles, setProfiles] = useState<ProfileOut[]>([]);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [profileId, setProfileId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!id) return;
    Promise.all([api.getMatch(id), api.listProfiles()])
      .then(([m, p]) => {
        setMatch(m);
        setProfiles(p);
        setSubject(m.draft?.subject ?? "");
        setBody(m.draft?.edited_body ?? m.draft?.body ?? "");
        setProfileId(m.profile.id);
      })
      .catch((e) => setError(e.message));
  }, [id]);

  if (error) return <p className="error">Error: {error}</p>;
  if (!match) return <p>Cargando...</p>;

  const act = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
      navigate("/");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="detail">
      <h2>
        {match.job_title} — {match.company_name}
      </h2>
      <p className="meta">
        {match.location ?? "sin ubicación"} · {match.remote_type} · {match.department ?? "—"} ·{" "}
        <a href={match.job_url} target="_blank" rel="noreferrer">
          ver oferta original
        </a>
      </p>

      <section>
        <h3>Fit analysis (score: {match.llm_fit_score ?? "—"})</h3>
        <p>{match.llm_fit_rationale}</p>
        <div className="skills-gaps">
          <div>
            <strong>Matched skills</strong>
            <ul>{match.matched_skills?.map((s) => <li key={s}>{s}</li>)}</ul>
          </div>
          <div>
            <strong>Gaps</strong>
            <ul>{match.gaps?.map((g) => <li key={g}>{g}</li>)}</ul>
          </div>
        </div>
      </section>

      <section>
        <h3>Descripción de la oferta</h3>
        <pre className="job-description">{match.description_text}</pre>
      </section>

      <section>
        <h3>Borrador (editable)</h3>
        <label>
          Perfil / CV
          <select value={profileId} onChange={(e) => setProfileId(e.target.value)}>
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Subject
          <input value={subject} onChange={(e) => setSubject(e.target.value)} />
        </label>
        <label>
          Body
          <textarea rows={14} value={body} onChange={(e) => setBody(e.target.value)} />
        </label>
      </section>

      <div className="actions">
        <button
          disabled={busy}
          onClick={() => act(() => api.approveMatch(match.id, subject, body, profileId))}
        >
          Aprobar
        </button>
        <button disabled={busy} onClick={() => act(() => api.skipMatch(match.id))}>
          Skip
        </button>
        <button className="danger" disabled={busy} onClick={() => act(() => api.rejectMatch(match.id))}>
          Rechazar
        </button>
      </div>
    </div>
  );
}
