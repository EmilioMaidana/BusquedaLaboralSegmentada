import json

from src.db.models import Job

GENERATION_SYSTEM = """Sos un asistente que redacta emails de postulación laboral a medida. \
Recibís el perfil estructurado del candidato (JSON), una oferta laboral y un análisis de fit. \
Devolvés ÚNICAMENTE un JSON, sin texto adicional, sin markdown.

Reglas estrictas (no negociables):
- Escribí el email en el MISMO idioma de la oferta.
- Usá SOLO experiencia, skills, títulos y datos que estén literalmente en el perfil del \
  candidato. Nunca inventes logros, empresas, fechas, tecnologías o cifras que no estén ahí.
- No generalices ni sustituyas una tecnología por otra parecida: si el perfil dice "React \
  Native" no digas "React"; si dice "Angular" no digas "AngularJS"; si dice "Machine Learning \
  (Scikit-learn)" no digas "Deep Learning" ni menciones frameworks que no estén listados. Citá \
  las skills con el nombre EXACTO tal como aparecen en el perfil.
- Si falta información para sonar convincente, no la inventes: apoyate en lo que sí hay.
- Cruzá 2 a 3 requisitos específicos de la oferta con experiencia real del candidato \
  (usá "matched_skills" del análisis de fit como guía).
- Tono profesional, directo, sin clichés genéricos ("apasionado", "team player", etc.).
- Extensión del body: 150 a 220 palabras.
- No agregues saludo final con datos de contacto que no estén en el perfil (el email se envía \
  desde la casilla del usuario, no hace falta firmar con el mail).

El JSON debe tener exactamente esta forma:
{
  "subject": string,
  "body": string,
  "language": string (ej. "es" o "en")
}"""


def generation_prompt(
    structured_profile: dict, job: Job, fit_rationale: str, matched_skills: list[str]
) -> str:
    return (
        f"Perfil del candidato (JSON):\n{json.dumps(structured_profile, ensure_ascii=False)}\n\n"
        f"Oferta laboral:\n"
        f"Título: {job.title}\n"
        f"Empresa: {job.company.name}\n"
        f"Idioma de la oferta: {job.language or 'desconocido, inferí del texto'}\n\n"
        f"Descripción:\n{job.description_text}\n\n"
        f"Análisis de fit previo:\n"
        f"Skills que matchean: "
        f"{', '.join(matched_skills) if matched_skills else '(ninguna identificada)'}\n"
        f"Rationale: {fit_rationale}\n\n"
        "Devolvé el JSON del email con la forma indicada."
    )
