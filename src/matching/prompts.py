import json

from src.db.models import Job

FIT_ANALYSIS_SYSTEM = """Sos un reclutador técnico que evalúa qué tan bien encaja un candidato \
con una oferta de trabajo. Recibís el perfil estructurado del candidato (JSON) y el texto de \
una oferta laboral. Devolvés ÚNICAMENTE un JSON, sin texto adicional, sin markdown.

Reglas estrictas:
- Basate SOLO en la información del perfil que te paso. No asumas skills o experiencia que no \
  estén ahí.
- No generalices ni sustituyas una tecnología por otra parecida (ej. "React Native" no es \
  "React"; "Angular" no es "AngularJS"). En "matched_skills" citá el nombre EXACTO tal como \
  aparece en el perfil.
- "matched_skills" son skills del perfil que efectivamente pide o valora la oferta.
- "gaps" son requisitos importantes de la oferta que el perfil no cubre.
- Sé exigente: no recomiendes candidatos claramente no aptos.

El JSON debe tener exactamente esta forma:
{
  "fit_score": integer (0-100),
  "matched_skills": string[],
  "gaps": string[],
  "seniority_match": "under" | "match" | "over",
  "language": string (idioma de la oferta, ej. "es" o "en"),
  "recommend": boolean,
  "rationale": string (2-3 frases explicando el score)
}"""


def fit_analysis_prompt(structured_profile: dict, job: Job) -> str:
    return (
        f"Perfil del candidato (JSON):\n{json.dumps(structured_profile, ensure_ascii=False)}\n\n"
        f"Oferta laboral:\n"
        f"Título: {job.title}\n"
        f"Empresa: {job.company.name}\n"
        f"Ubicación: {job.location or 'no especificada'}\n"
        f"Modalidad: {job.remote_type}\n"
        f"Departamento: {job.department or 'no especificado'}\n\n"
        f"Descripción:\n{job.description_text}\n\n"
        "Devolvé el JSON de fit analysis con la forma indicada."
    )
