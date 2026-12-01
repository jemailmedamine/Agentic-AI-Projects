
import os
from dotenv import load_dotenv
from langchain_nvidia_ai_endpoints import ChatNVIDIA

load_dotenv()

api_key = os.getenv("NVIDIA_API_KEY")

if not api_key:
    raise ValueError("NVIDIA_API_KEY introuvable dans le fichier .env")

llm = ChatNVIDIA(
    model="nvidia/nemotron-3.5-super-vl-120b-a12b",
    nvidia_api_key=api_key,
    temperature=1,
    top_p=0.95,
    max_completion_tokens=4096,
    chat_template_kwargs={"enable_thinking": True}
)
