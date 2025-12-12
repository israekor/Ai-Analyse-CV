from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from fastapi import FastAPI, UploadFile, File, Form
import json
import re
from datetime import datetime
from PyPDF2 import PdfReader
import ollama


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------------------------------------------------------
# ---               EXTRACTION JSON ROBUSTE                        ---
# -------------------------------------------------------------------

def extract_json(model_output: str):
    try:
        match = re.search(r"\{[\s\S]*\}", model_output)
        if match:
            return json.loads(match.group(0))
        return None
    except:
        return None


# -------------------------------------------------------------------
# ---                  EXTRACTION TEXTE PDF                        ---
# -------------------------------------------------------------------

def extract_text_from_pdf(file_bytes: bytes) -> str:
    from io import BytesIO
    pdf = PdfReader(BytesIO(file_bytes))
    text = ""
    for page in pdf.pages:
        text += page.extract_text() or ""
    return text

# -------------------------------------------------------------------
# ---                PROMPT EXTRACTION CV                          ---
# -------------------------------------------------------------------


PROMPT_TEMPLATE = """
Tu es un assistant d'extraction. Tu renvoies UNIQUEMENT du JSON valide.
Pas d'explication, pas de texte avant, pas de texte après.
Format obligatoire :

{{
  "titre": "",
  "compétences": {{
    "hard": [],
    "soft": []
  }},
  "expérience": "",
  "éducation": ""
}}

CV :
{cv}
"""


# -------------------------------------------------------------------
# ---              PROMPT MATCHING IA                             ---
# -------------------------------------------------------------------

MATCHING_PROMPT = """
Calcule le score de matching CV vs poste (0-100) et renvoie un JSON strict :

{{
  "score_global": 0,
  "details": {{
    "hard_skills_match": "",
    "soft_skills_match": "",
    "experience_match": "",
    "justification": ""
  }}
}}

CV :
{cv_json}

Poste :
{job_json}
"""


# -------------------------------------------------------------------
# ---                      ROUTE : /analyze                        ---
# -------------------------------------------------------------------

@app.post("/analyze")
async def analyze_cv(file: UploadFile = File(...)):
    file_bytes = await file.read()
    cv_text = extract_text_from_pdf(file_bytes)

    if not cv_text.strip():
        return {"error": "Impossible d'extraire le texte du PDF."}

    prompt = PROMPT_TEMPLATE.format(cv=cv_text)

    response = ollama.chat(
        model="phi3.5:latest",
        messages=[{"role": "user", "content": prompt}],
        stream=False
    )

    cv_json = extract_json(response["message"]["content"])

    if not cv_json:
        return {
            "error": "Impossible d'extraire un JSON valide.",
        }

    return {
        "result": cv_json,
    }


# -------------------------------------------------------------------
# ---                      ROUTE : /match                          ---
# -------------------------------------------------------------------

@app.post("/match")
async def match_cv(
    file: UploadFile = File(...),
    job_json: str = Form(...)
):
    # 1) → Réutiliser EASY la route /analyze
    analyze_response = await analyze_cv(file)

    if "error" in analyze_response:
        return {
            "error": "Erreur lors de l'analyse du CV.",
            "details": analyze_response
        }

    cv_json = analyze_response["result"]

    # 2) Charger le JSON du poste
    try:
        job_data = json.loads(job_json)
    except json.JSONDecodeError:
        return {"error": "Le JSON du poste est invalide."}

    # 3) Préparer le prompt matching
    prompt_match = MATCHING_PROMPT.format(
        cv_json=json.dumps(cv_json, ensure_ascii=False),
        job_json=json.dumps(job_data, ensure_ascii=False)
    )

    # 4) Lancer Ollama pour calculer le matching
    response_match = ollama.chat(
        model="phi3.5:latest",
        messages=[{"role": "user", "content": prompt_match}],
        stream=False
    )

    match_json = extract_json(response_match["message"]["content"])

    if not match_json:
        return {
            "error": "Erreur JSON lors du matching.",
            "raw": response_match["message"]["content"]
        }

    # 5) Retour : matching + CV + Job
    return {
        "match_result": match_json,
        "cv": cv_json,
        "poste": job_data
    }


# -------------------------------------------------------------------
# ---                           MAIN                               ---
# -------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, timeout_keep_alive=300)
