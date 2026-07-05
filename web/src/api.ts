const API_BASE = "http://localhost:8000";

export interface MatchListItem {
  id: string;
  job_title: string;
  company_name: string;
  location: string | null;
  remote_type: string;
  language: string | null;
  llm_fit_score: number | null;
  similarity_score: number | null;
  profile_name: string;
  status: string;
}

export interface ProfileOut {
  id: string;
  name: string;
  role: string;
  language: string;
}

export interface DraftOut {
  id: string;
  channel: string;
  subject: string | null;
  body: string;
  edited_body: string | null;
  language: string;
  approved_at: string | null;
}

export interface MatchDetail extends MatchListItem {
  job_url: string;
  apply_url: string;
  department: string | null;
  description_text: string;
  llm_fit_rationale: string | null;
  matched_skills: string[] | null;
  gaps: string[] | null;
  profile: ProfileOut;
  draft: DraftOut | null;
}

export interface ApplicationOut {
  id: string;
  match_id: string;
  channel: string;
  status: string;
  apply_url: string | null;
  sent_at: string | null;
  follow_up_at: string | null;
  notes: string | null;
  job_title: string;
  company_name: string;
  profile_name: string;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(body.detail ?? `Request failed: ${response.status}`);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

export const api = {
  listMatches: (status = "pending_review") =>
    request<MatchListItem[]>(`/matches?status=${encodeURIComponent(status)}`),
  getMatch: (id: string) => request<MatchDetail>(`/matches/${id}`),
  approveMatch: (id: string, subject: string, editedBody: string, profileId: string) =>
    request<MatchDetail>(`/matches/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ subject, edited_body: editedBody, profile_id: profileId }),
    }),
  rejectMatch: (id: string) => request<MatchListItem>(`/matches/${id}/reject`, { method: "POST" }),
  skipMatch: (id: string) => request<MatchListItem>(`/matches/${id}/skip`, { method: "POST" }),
  listApplications: (status?: string) =>
    request<ApplicationOut[]>(`/applications${status ? `?status=${status}` : ""}`),
  sendEmail: (id: string) => request<void>(`/applications/${id}/send-email`, { method: "POST" }),
  prepareFormfill: (id: string) =>
    request<{ apply_url: string; command: string; note: string }>(
      `/applications/${id}/prepare-formfill`,
      { method: "POST" },
    ),
  listProfiles: () => request<ProfileOut[]>(`/profiles`),
  updateApplication: (
    id: string,
    body: { status?: string; notes?: string; follow_up_at?: string },
  ) => request<ApplicationOut>(`/applications/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
};
