import os
from fastapi import Depends, FastAPI  # type: ignore
from fastapi.responses import StreamingResponse  # type: ignore
from pydantic import BaseModel  # type: ignore
from fastapi_clerk_auth import ClerkConfig, ClerkHTTPBearer, HTTPAuthorizationCredentials  # type: ignore
from openai import OpenAI  # type: ignore
from dotenv import load_dotenv  # type: ignore

load_dotenv(override=True)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
google_api_key = os.getenv("GOOGLE_API_KEY")
gemini = OpenAI(base_url=GEMINI_BASE_URL, api_key=google_api_key)

app = FastAPI()

clerk_config = ClerkConfig(jwks_url=os.getenv("CLERK_JWKS_URL"))
clerk_guard = ClerkHTTPBearer(clerk_config)


class Visit(BaseModel):
    patient_name: str
    date_of_visit: str
    notes: str

system_prompt = """
You are provided with notes written by a doctor from a patient's visit.
Your job is to summarize the visit for the doctor and provide an email.
Reply with exactly three sections with the headings:
### Summary of visit for the doctor's records
### Next steps for the doctor
### Draft of email to patient in patient-friendly language

Formatting rules (STRICT):
- Output must be valid Markdown.
- Use the exact headings above, each on its own line, and include a blank line after each heading.
- Use short paragraphs (1–3 sentences) separated by a blank line.
- For bullet points, use only "- " (dash + space). Do not use "*" as bullets.
- For numbered lists, use "1. ", "2. ", etc., each item on its own line.
- Leave one blank line between paragraphs and lists.
- Do not run headings into text (e.g. never "###Summary..."); always "### Summary...".
- Avoid excessive bolding; use **bold** sparingly for 1–2 key phrases max per section.
"""


def user_prompt_for(visit: Visit) -> str:
    return f"""Create the summary, next steps and draft email for:
Patient Name: {visit.patient_name}
Date of Visit: {visit.date_of_visit}
Notes:
{visit.notes}"""


@app.post("/api")
def consultation_summary(
    visit: Visit,
    creds: HTTPAuthorizationCredentials = Depends(clerk_guard),
):
    user_id = creds.decoded["sub"]
    if not google_api_key:
        return "Error: GOOGLE_API_KEY no está configurada en las variables de entorno."

    prompt = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt_for(visit)},
    ]

    stream = gemini.chat.completions.create(
        model="gemini-2.5-flash",
        messages=prompt,
        stream=True,
    )

    def event_stream():
        for chunk in stream:
            text = chunk.choices[0].delta.content
            if text:
                lines = text.split("\n")
                for line in lines[:-1]:
                    yield f"data: {line}\n\n"
                    yield "data: \n\n"
                yield f"data: {lines[-1]}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# import os
# from fastapi import Depends, FastAPI  # type: ignore
# from fastapi.responses import StreamingResponse  # type: ignore
# from fastapi_clerk_auth import ClerkConfig, ClerkHTTPBearer, HTTPAuthorizationCredentials  # type: ignore
# from openai import OpenAI  # type: ignore
# from dotenv import load_dotenv  # type: ignore

# load_dotenv(override=True)

# GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
# google_api_key = os.getenv("GOOGLE_API_KEY")
# gemini = OpenAI(base_url=GEMINI_BASE_URL, api_key=google_api_key)

# app = FastAPI()

# clerk_config = ClerkConfig(jwks_url=os.getenv("CLERK_JWKS_URL"))
# clerk_guard = ClerkHTTPBearer(clerk_config)


# @app.get("/api")
# def idea(creds: HTTPAuthorizationCredentials = Depends(clerk_guard)):
#         user_id = creds.decoded["sub"]
#         if not google_api_key:
#             return "Error: GOOGLE_API_KEY no está configurada en las variables de entorno."

#         prompt = [
#             {
#                 "role": "user",
#                 "content": (
#                     "Escribe UNA idea de negocio para agentes de IA en ESPAÑOL.\n"
#                     "Devuélvela como Markdown bien formateado con:\n"
#                     "- Un título (##)\n"
#                     "- Secciones (###) para: Problema, Solución, Cliente ideal, Cómo se construye, Monetización\n"
#                     "- Listas con viñetas y/o numeradas, con saltos de línea entre secciones\n"
#                     "\n"
#                     "Reglas IMPORTANTES de formato:\n"
#                     "- Para viñetas usa SOLO guiones: cada ítem debe empezar con \"- \" (guion + espacio)\n"
#                     "- No uses asteriscos (*) para viñetas porque rompen el Markdown (se interpretan como negrita/cursiva)\n"
#                     "- Cada viñeta en su propia línea y deja una línea en blanco antes de empezar una lista\n"
#                     "- Para listas numeradas usa \"1. \", \"2. \", etc., cada una en su propia línea\n"
#                     "- No pegues frases con números (ej: '...texto.1.') — deja un salto de línea antes de listas numeradas\n"
#                 ),
#             }
#         ]

#         stream = gemini.chat.completions.create(
#             model="gemini-2.5-flash",
#             messages=prompt,
#             stream=True,
#         )

#         def event_stream():
#             for chunk in stream:
#                 text = chunk.choices[0].delta.content
#                 if text:
#                     lines = text.split("\n")
#                     for line in lines[:-1]:
#                         yield f"data: {line}\n\n"
#                         yield "data: \n\n"
#                     yield f"data: {lines[-1]}\n\n"

#         return StreamingResponse(event_stream(), media_type="text/event-stream")
