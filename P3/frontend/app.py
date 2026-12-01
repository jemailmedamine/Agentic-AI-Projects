import json
import requests
import os
import requests
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv


# Configuration
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

API_URL = os.getenv(
    "BACKEND_URL",
    "http://localhost:8000"
)


st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="wide"
)


# Initialisation de la session
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None


# Fonctions API

def get_conversations():

    try:

        response = requests.get(
            f"{API_URL}/conversations",
            timeout=30
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException as e:

        st.error(f"Erreur API : {e}")
        return []


def get_messages(conversation_id):

    try:

        response = requests.get(
            f"{API_URL}/conversations/{conversation_id}",
            timeout=30
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException as e:

        st.error(f"Erreur API : {e}")
        return []


def send_message_stream(message, conversation_id, placeholder):

    full_response = ""
    new_conversation_id = conversation_id
    completed = False
    try:

        with requests.post(
            f"{API_URL}/chat/stream",
            json={
                "message": message,
                "conversation_id": conversation_id
            },
            stream=True,
            timeout=(30, 600)
        ) as response:

            response.raise_for_status()

            # Lire les événements SSE
            for line in response.iter_lines(decode_unicode=True):

                if not line:
                    continue

                if isinstance(line, bytes):
                    line = line.decode("utf-8")

                if not line.startswith("data: "):
                    continue

                data = json.loads(line[6:])

                event_type = data.get("type")

                # Début de la génération
                if event_type == "start":

                    new_conversation_id = data[
                        "conversation_id"
                    ]

                # Réception d'un token
                elif event_type == "token":

                    token = data.get("content", "")

                    full_response += token

                    # Affichage progressif
                    placeholder.markdown(
                        full_response + " ▌"
                    )

                # Fin de génération
                elif event_type == "done":
                    completed = True
                    placeholder.markdown(
                        full_response
                    )

                # Gestion des erreurs
                elif event_type == "error":

                    raise RuntimeError(
                        data.get("content", "Erreur inconnue")
                    )

        return new_conversation_id, full_response, completed

    except Exception as e:

        placeholder.error(
            f"Erreur pendant le streaming : {e}"
        )

        return new_conversation_id, full_response, False

# Sidebar

with st.sidebar:

    st.title("🤖 AI Chatbot")

    st.caption("Powered by NVIDIA Nemotron")

    if st.button(
        "➕ Nouvelle conversation",
        use_container_width=True
    ):

        st.session_state.conversation_id = None
        st.rerun()

    st.divider()

    st.subheader("Historique")

    conversations = get_conversations()

    for conversation in conversations:

        conv_id = conversation["id"]

        title = conversation["title"]

        if st.button(
            title,
            key=f"conv_{conv_id}",
            use_container_width=True
        ):

            st.session_state.conversation_id = conv_id
            st.rerun()



# Main interface

st.title("Assistant IA")

st.caption(
    "Powered by NVIDIA Nemotron 3.5 Super VL"
)


# Récupérer l'historique

conversation_id = st.session_state.conversation_id

if conversation_id:

    history = get_messages(conversation_id)

else:

    history = []


# Afficher les anciens messages

for message in history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# Zone de saisie

user_input = st.chat_input(
    "Posez votre question..."
)


if user_input:

    # Afficher la question
    with st.chat_message("user"):

        st.markdown(user_input)

    # Afficher la réponse progressivement
    with st.chat_message("assistant"):

        placeholder = st.empty()

        with st.spinner("Connexion au modèle..."):

            new_id, answer, completed = send_message_stream(
            message=user_input,
            conversation_id=st.session_state.conversation_id,
            placeholder=placeholder
        )

            st.session_state.conversation_id = new_id

            if completed:
                st.rerun()


# streamlit run frontend/app.py