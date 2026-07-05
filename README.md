# Job Copilot

Copiloto **personal** de postulaciones laborales. Agrega ofertas desde APIs públicas de ATS
(Greenhouse, Lever, Ashby), las matchea contra tus perfiles de CV, genera borradores de
email/carta a medida y los deja en una cola de revisión humana. **Nunca envía nada sin tu
aprobación explícita.**

No es un bot de aplicación masiva. No automatiza LinkedIn/Indeed ni evade anti-abuso.

## Estado del build

- [x] Fase 0 · Gate 1 — Scaffold, docker-compose, config, modelos, migración inicial
- [x] Fase 0 · Gate 2 — Parser de CV + `ingest-cvs`
- [x] Fase 0 · Gate 3 — Adaptadores ATS + `fetch-jobs`
- [x] Fase 0 · Gate 4 — Embeddings + matching + generación
- [x] Fase 0 · Gate 5 — API + UI de revisión
- [x] Fase 0 · Gate 6 — Delivery por Gmail
- [x] Fase 1 — Form-fill asistido, tracking board, follow-ups
- [x] Suite de tests (adaptadores ATS, schema del parser, smoke test del pipeline)

## Quickstart (asumiendo que ya hiciste el setup una vez)

```bash
docker compose up -d
docker compose exec worker python -m src.pipeline.fetch_jobs
docker compose exec worker python -m src.pipeline.run_matching
cd web && npm run dev   # -> http://localhost:5173
```

Revisá la cola, aprobá lo que tenga sentido, y desde "Aprobados" enviá por email o abrí el
form-fill asistido.

## Setup

### 1. Requisitos

- Docker + Docker Compose (con soporte GPU vía `nvidia-container-toolkit` si querés que los
  embeddings locales corran en GPU; si no hay GPU, `sentence-transformers` cae a CPU solo).
- [Ollama](https://ollama.com) corriendo en el host con el modelo elegido descargado (por
  defecto `gemma4:e2b`). El contenedor `worker`/`api` le pega a
  `http://host.docker.internal:11434`.
- Node 20+ para la UI de revisión.

### 2. Variables de entorno

```bash
cp .env.example .env
```

Configuración por defecto: `LLM_PROVIDER=ollama` (usa tu Ollama local, no hace falta API key) y
`EMBEDDING_PROVIDER=local` (`sentence-transformers`, usa GPU si está disponible). Si en el
futuro querés cambiar a Anthropic/OpenAI/Voyage, el puerto ya está pensado para eso — hoy solo
están implementados los adaptadores Ollama y local.

### 3. Levantar los servicios

```bash
docker compose up -d --build
curl http://localhost:8000/health   # -> {"status": "ok"}
```

Esto levanta `db` (Postgres 16 + pgvector), `api` (FastAPI, corre migraciones Alembic al
arrancar) y `worker` (contenedor idle para correr los comandos CLI del pipeline).

### 4. Cargar tus CVs

Poné tus 4 PDFs en `data/cvs/` siguiendo la convención de nombre `cv_{role}_{lang}.pdf`, por
ejemplo:

```
data/cvs/cv_developer_es.pdf
data/cvs/cv_developer_en.pdf
data/cvs/cv_data_es.pdf
data/cvs/cv_data_en.pdf
```

`role` es `developer` o `data`; `lang` es `es` o `en`. Luego corré:

```bash
docker compose exec worker python -m src.pipeline.ingest_cvs
```

### 5. Agregar empresas target

Editá `data/companies.yaml`. `token` es el slug que aparece en la URL pública del board:

- Greenhouse: `https://job-boards.greenhouse.io/{token}` → API: `boards-api.greenhouse.io/v1/boards/{token}/jobs`
- Lever: `https://jobs.lever.co/{token}` → API: `api.lever.co/v0/postings/{token}`
- Ashby: `https://jobs.ashbyhq.com/{token}` → API: `api.ashbyhq.com/posting-api/job-board/{token}`

Ya viene precargado con 2 empresas reales verificadas por cada ATS (GitLab/Coinbase,
Qonto/Pipedrive, Ramp/Linear).

### 6. Comandos CLI (pipeline)

Corren dentro del contenedor `worker`:

```bash
docker compose exec worker python -m src.pipeline.ingest_cvs      # parsear CVs -> profiles
docker compose exec worker python -m src.pipeline.fetch_jobs      # traer ofertas de companies.yaml
docker compose exec worker python -m src.pipeline.run_matching    # scoring + generación de borradores
docker compose exec worker python -m src.pipeline.follow_ups      # marcar recordatorios de seguimiento
```

Para automatizarlos con cron, agregá una entrada de crontab en el host que ejecute
`docker compose exec -T worker python -m src.pipeline.<comando>` en el intervalo deseado.

### 7. UI de revisión

```bash
cd web
npm install
npm run dev
```

Abrí `http://localhost:5173`. Pantallas:

- **Cola** (`/`): matches `pending_review`, ordenados por fit score.
- **Detalle** (`/matches/:id`): JD completa, fit analysis (matched skills / gaps), borrador
  editable (subject + body), selector de perfil/CV, botones Aprobar / Rechazar / Skip.
- **Aprobados** (`/approved`): aplicaciones aprobadas, con "Enviar por email" y "Abrir y
  autocompletar" (form-fill asistido).
- **Tracking** (`/tracking`): kanban por estado (`draft`/`approved`/`sent`/`replied`/
  `interview`/`rejected`/`ghosted`), con transición manual y notas por aplicación.

Requiere que la API esté corriendo en `http://localhost:8000` (`docker compose up`).

### 8. Delivery por Gmail

1. En [Google Cloud Console](https://console.cloud.google.com/): creá un proyecto, habilitá la
   **Gmail API**, y creá credenciales OAuth 2.0 de tipo **Desktop app**. Descargá el JSON y
   guardalo como `secrets/gmail_credentials.json`.
2. Completá `TEST_RECIPIENT_EMAIL` en `.env` con una casilla tuya (el envío real a empresas no
   está automatizado — este comando manda a tu propia casilla de prueba; el "enviar" real de
   cada postulación sigue siendo una acción tuya, un click por vez, desde la UI).
3. Corré el flujo de autorización **una sola vez**, publicando el puerto para el callback OAuth:
   ```bash
   docker compose run --rm -p 8090:8090 --entrypoint python worker -m src.pipeline.gmail_auth
   ```
   Va a imprimir una URL. Abrila en tu navegador, iniciá sesión y aprobá el acceso de solo
   *envío* (`gmail.send`). El token queda guardado en `secrets/gmail_token.json` y se reusa en
   adelante (se refresca solo).
4. Desde la UI, en "Aprobados", el botón **"Enviar por email"** manda de verdad: adjunta el CV
   correcto según el perfil del match, marca `applications.status=sent` y registra el evento.
5. Si `.env` cambió después de que los contenedores ya estaban corriendo, recreá `api`/`worker`
   para que tomen las variables nuevas: `docker compose up -d --force-recreate api worker`.

### 9. Form-fill asistido (Fase 1)

La API corre en Docker (sin display), así que no puede abrir una ventana de navegador real. Por
eso este comando se corre **en tu máquina, fuera de Docker**:

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows; .venv/bin/activate en Linux/Mac
pip install -e ".[formfill]"
python -m playwright install chromium
```

Desde la pantalla "Aprobados" de la web, el botón **"Abrir y autocompletar"** te devuelve el
comando exacto a pegar en tu terminal (con `DATABASE_URL` apuntando a `localhost` en vez de
`db`, porque corre fuera de la red de Docker). Ese comando abre un Chromium real y visible,
prellena los campos que pueda identificar (nombre, email, teléfono, ubicación) y sube tu CV a
los campos de archivo que encuentre. **Nunca hace click en enviar/submit** — vos revisás,
completás lo que falte, y enviás el formulario a mano.

### 10. Tracking board y follow-ups (Fase 1)

- Pantalla **Tracking** (`/tracking`, ver punto 7): kanban con transición manual de estado y
  notas por aplicación.
- CLI de recordatorios:
  ```bash
  docker compose exec worker python -m src.pipeline.follow_ups
  ```
  Marca `follow_up_at` en las `applications` con `status=sent` y sin respuesta hace más de
  `FOLLOW_UP_AFTER_DAYS` (default 5) días. **No envía nada por su cuenta** — solo deja la marca
  para que la veas en el tracking board y decidas vos. Para automatizarlo, agregalo a un cron
  del host igual que los otros comandos del pipeline.

## Testing

```bash
docker compose exec worker pip install -e ".[dev]"   # una sola vez por contenedor
docker compose exec worker python -m pytest -v
docker compose exec worker python -m ruff check src tests
```

- `tests/sources/` — un adaptador ATS por archivo, contra **fixtures grabadas** (respuestas
  JSON reales de Greenhouse/Lever/Ashby en `tests/fixtures/`), verificando la normalización a
  `JobPosting` (incluyendo el des-escapado de HTML de Greenhouse y el fallback de
  `remote_type`/`department`).
- `tests/parsing/test_cv_parser.py` — valida el esquema `CVProfile` contra un `LLMClient` fake
  (sin llamadas reales): éxito al primer intento, reintento tras una respuesta inválida, y
  falla después de 2 intentos.
- `tests/pipeline/test_smoke.py` — pipeline completo *fetch (mockeado) → match → draft*, con
  los puertos `Embedder` y `LLMClient` reemplazados por fakes deterministas. Corre contra la
  base real (para ejercitar pgvector de verdad) pero crea y borra sus propias filas.

## Migraciones

```bash
docker compose exec api alembic revision --autogenerate -m "mensaje"
docker compose exec api alembic upgrade head
```

## Arquitectura

Puertos/adaptadores (`src/core/ports.py`): `ATSSource`, `LLMClient`, `Embedder`, `Mailer`. Cada
proveedor concreto (Greenhouse/Lever/Ashby, Ollama, sentence-transformers local, Gmail)
implementa uno de estos puertos, así que cambiar de proveedor es un adaptador nuevo, no un
rediseño.

## Limitaciones conocidas

- El modelo local (`gemma4:e2b` vía Ollama) es chico y, pese a las instrucciones estrictas de
  no fabricar, puede cometer imprecisiones sutiles (por ejemplo generalizar "React Native" como
  "React" — nos pasó durante el desarrollo). El prompt de generación tiene una regla explícita
  contra esto, pero **por eso la revisión humana antes de aprobar/enviar es obligatoria, no
  opcional.**
- `paraphrase-multilingual-mpnet-base-v2` trunca a 384 tokens (`max_seq_length` en
  [embedder.py](src/matching/embedder.py)); descripciones de oferta muy largas se recortan, así
  que el matching se basa en la parte inicial de la JD (título + primeras responsabilidades),
  no en el texto completo.
- El envío por Gmail usa el scope mínimo `gmail.send`: podés mandar emails pero no leerlos de
  vuelta desde la app (es intencional, principio de mínimo privilegio).
- Las 6 empresas semilla de `companies.yaml` son todas de habla inglesa — con esos datos, los
  perfiles `-es` no van a generar matches. Sumá empresas con ofertas en español si querés
  probar ese lado.

## Restricciones de diseño (no negociables)

1. Solo fuentes/canales legítimos: APIs públicas de ATS + Gmail API + autocompletado asistido
   en la propia página del ATS. Nada de LinkedIn/Indeed automatizado ni scraping de esas
   plataformas.
2. Cero evasión anti-abuso (sin captcha solving, proxies, fingerprint spoofing).
3. Humano en el loop siempre: ningún email ni formulario se envía automáticamente.
4. Cero fabricación: el material generado nunca inventa experiencia/skills que no estén en el
   CV parseado.
5. Rate limits respetados, fetch idempotente con dedup por hash de contenido.
6. Secretos solo por `.env`, nunca commiteados.
