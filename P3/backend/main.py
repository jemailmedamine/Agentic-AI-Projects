
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import json

from fastapi.responses import StreamingResponse

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage
)

from backend.llm import llm
from backend.prompts import SYSTEM_PROMPT
from backend.database import (
    init_db,
    create_conversation,
    save_message,
    get_messages,
    get_conversations,
    conversation_exists
)


app = FastAPI(
    title="AI Chatbot API",
    description="Chatbot conversationnel avec NVIDIA Nemotron",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


class ChatRequest(BaseModel):

    message: str = Field(min_length=1, max_length=20000)

    conversation_id: str | None = None


class ChatResponse(BaseModel):

    conversation_id: str
    response: str


@app.get("/")
def home():

    return {
        "status": "online",
        "application": "AI Chatbot",
        "model": "nvidia/nemotron-3.5-super-vl-120b-a12b"
    }


@app.get("/conversations")
def list_conversations():

    return get_conversations()


@app.get("/conversations/{conversation_id}")
def conversation_history(conversation_id: str):

    if not conversation_exists(conversation_id):
        raise HTTPException(
            status_code=404,
            detail="Conversation introuvable"
        )

    return get_messages(conversation_id)



@app.post("/chat/stream")
def chat_stream(request: ChatRequest):

    question = request.message.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Le message ne peut pas être vide"
        )

    conversation_id = request.conversation_id

    # 1. Créer ou récupérer la conversation

    if conversation_id is None:

        conversation_id = str(uuid.uuid4())

        create_conversation(
            conversation_id,
            question[:60]
        )

    elif not conversation_exists(conversation_id):

        raise HTTPException(
            status_code=404,
            detail="Conversation introuvable"
        )

    # 2. Récupérer l'historique

    history = get_messages(conversation_id)
    history = history[-20:]

    # 3. Construire les messages

    messages = [
        SystemMessage(content=SYSTEM_PROMPT)
    ]

    for item in history:

        if item["role"] == "user":

            messages.append(
                HumanMessage(content=item["content"])
            )

        elif item["role"] == "assistant":

            messages.append(
                AIMessage(content=item["content"])
            )

    messages.append(
        HumanMessage(content=question)
    )

    # 4. Génération en streaming

    def generate():

        full_response = ""

        try:

            # Envoyer l'identifiant de conversation
            yield f"data: {json.dumps({'type': 'start', 'conversation_id': conversation_id})}\n\n"

            # Streaming Nemotron
            for chunk in llm.stream(messages):

                content = chunk.content

                if isinstance(content, str):

                    text = content

                elif isinstance(content, list):

                    text = "".join(
                        block.get("text", "")
                        for block in content
                        if isinstance(block, dict)
                    )

                else:

                    text = ""

                if text:

                    full_response += text

                    event = {
                        "type": "token",
                        "content": text
                    }

                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            # 5. Sauvegarder après génération complète

            save_message(
                conversation_id,
                "user",
                question
            )

            save_message(
                conversation_id,
                "assistant",
                full_response
            )

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:

            error = {
                "type": "error",
                "content": str(e)
            }

            yield f"data: {json.dumps(error, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000