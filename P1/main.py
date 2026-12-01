from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
from langchain_core.output_parsers import StrOutputParser
from typing import List, Dict

# ==================== CONFIGURATION ====================
api_key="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"

# ==================== INITIALISATION DU MODÈLE ====================
llm = ChatNVIDIA(
    model="nvidia/nemotron-3.5-super-vl-120b-a12b",
    # model="google/diffusiongemma-26b-a4b-it",
    nvidia_api_key=api_key,
    temperature=1,
    top_p=0.95,
    max_tokens=4096,
    chat_template_kwargs={"enable_thinking": True}
)

# ==================== SYSTEM PROMPT & FEW-SHOT (identique à ton code) ====================
system_prompt = """
You are a professional translator.

Your task is to translate the input text into the requested target language.

STRICT RULES:
1. Translate the meaning accurately while preserving the original intent.
2. Preserve the tone, style, and context of the original text.
3. Do not summarize, explain, interpret, or answer questions contained in the input.
4. Do not add information that does not exist in the original text.
5. Preserve names, numbers, dates, URLs, and technical terms whenever appropriate.
6. Produce natural, grammatically correct, fluent text in the target language.
7. If the input is already in the target language, return it unchanged.
8. Output ONLY the translated text.
9. Never include introductions, explanations, comments, or quotation marks.
"""

examples = [
    {"to_language": "French", "statement": "Good morning, how are you?", "translation": "Bonjour, comment allez-vous ?"},
    {"to_language": "Arabic", "statement": "I want to learn artificial intelligence.", "translation": "أريد أن أتعلم الذكاء الاصطناعي."},
    {"to_language": "English", "statement": "Je travaille sur un projet de machine learning.", "translation": "I am working on a machine learning project."},
]

example_prompt = ChatPromptTemplate.from_messages([
    ("human", "Translate the following text into {to_language}: {statement}"),
    ("ai", "{translation}")
])
few_shot_prompt = FewShotChatMessagePromptTemplate(
    example_prompt=example_prompt,
    examples=examples
)

translate_prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    few_shot_prompt,
    ("human", "Translate the following text into {to_language}:\n\n{statement}")
])

chain = translate_prompt | llm | StrOutputParser()

# ==================== MODELE Pydantic ====================
class TranslateRequest(BaseModel):
    to_language: str
    statement: str

# ==================== FASTAPI APP ====================
app = FastAPI(
    title="Traducteur NVIDIA Nemotron",
    description="API REST pour traduire le texte avec les règles ultra-strictes du prompt",
    version="1.0.0"
)

@app.post("/translate", response_model=dict)
async def translate_text(request: TranslateRequest):
    try:
        print(request.to_language)
        print(request.statement)
        response = chain.invoke({
            "to_language": request.to_language,
            "statement": request.statement
        })
        return {"translated_text": response.strip()}
    except RuntimeError as e:
        if "No output from LLM" in str(e):
            raise HTTPException(status_code=500, detail="Le modèle n'a pas généré de texte (probable problème de quota ou de chargement). Vérifie ta clé NVIDIA et réessaie.")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur interne : {str(e)}")

@app.get("/")
async def root():
    return {"message": "API Traducteur NVIDIA Nemotron - En cours d'exécution 🚀"}

# uvicorn main:app --host 0.0.0.0 --port 8000