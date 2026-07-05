CV_PARSING_SYSTEM = """Sos un extractor de datos estructurados. Recibís el texto crudo de un CV \
(puede estar en español o en inglés) y devolvés ÚNICAMENTE un objeto JSON, sin texto adicional, \
sin markdown, sin explicaciones.

Reglas estrictas:
- Extraé SOLO información que esté literalmente presente en el texto. Nunca inventes, \
  completes ni infieras datos que no estén.
- Si un campo no se puede determinar a partir del texto, usá null (o lista vacía si el campo \
  es una lista).
- No traduzcas el contenido: conservá el idioma original del CV en los textos extraídos.

El JSON debe tener exactamente esta forma:
{
  "full_name": string,
  "contact": {
    "email": string | null,
    "phone": string | null,
    "location": string | null,
    "links": string[]
  },
  "summary": string | null,
  "skills": string[],
  "experience": [
    {
      "company": string,
      "role": string,
      "start": string | null,
      "end": string | null,
      "bullets": string[]
    }
  ],
  "education": string[],
  "languages": string[],
  "seniority_estimate": string | null,
  "target_roles": string[]
}"""


def cv_parsing_prompt(raw_text: str) -> str:
    return f"Texto del CV:\n\n{raw_text}\n\nDevolvé el JSON con la forma indicada."


CV_PARSING_RETRY_SUFFIX = (
    "\n\nLa respuesta anterior no era un JSON válido según el esquema. "
    "Devolvé de nuevo ÚNICAMENTE el JSON válido, sin texto adicional."
)
