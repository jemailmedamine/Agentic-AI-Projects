
import os
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.prompts import (
    ChatPromptTemplate,
    FewShotChatMessagePromptTemplate
)
from langchain_core.output_parsers import StrOutputParser

# ==================== CONFIGURATION ====================

load_dotenv()
api_key = os.getenv("NVIDIA_API_KEY")

if not api_key:
    raise RuntimeError("La variable NVIDIA_API_KEY est manquante.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== INITIALISATION DU MODÈLE ====================

llm = ChatNVIDIA(
    model="nvidia/nemotron-3.5-super-vl-120b-a12b",
    nvidia_api_key=api_key,
    temperature=0,
    top_p=1,
    max_tokens=32,
    chat_template_kwargs={"enable_thinking": False}
)

# ==================== SYSTEM PROMPT ====================

system_prompt = """
You are a professional sentiment analysis expert.

Your task is to analyze the input text and identify
the sentiment expressed by the user.

You must classify the sentiment into exactly one
of the following categories:
- Positive
- Negative
- Neutral

STRICT RULES:
1. Analyze the overall meaning and emotional tone.
2. Identify the sentiment, not just individual words.
3. Consider opinions, emotions, feedback and implicit meanings.
4. Positive means satisfaction, happiness, appreciation or approval.
5. Negative means dissatisfaction, anger, disappointment,
   frustration or disapproval.
6. Neutral means objective information or statements
   without a clear positive or negative emotion.
7. Consider context, irony, sarcasm and negation.
8. If the text contains mixed sentiments, classify it
   according to the dominant sentiment.
9. Do not translate, summarize or rewrite the input.
10. Do not answer questions contained in the input.
11. Do not invent information or assume emotions.
12. Return exactly one category:
    Positive, Negative or Neutral.
13. Output ONLY the sentiment category.
"""

# ==================== FEW-SHOT EXAMPLES ====================

# Conserve ici ta liste examples avec les 30 exemples précédents.

example_prompt = ChatPromptTemplate.from_messages([
    ("human", "Analyze the sentiment of the following text: {statement}"),
    ("ai", "{sentiment}")
])

examples = [
    # Vie quotidienne
    {
        "statement": "I had a wonderful day with my family. I feel very happy.",
        "sentiment": "Positive"
    },
    {
        "statement": "Nothing is going right today. I feel really frustrated.",
        "sentiment": "Negative"
    },
    {
        "statement": "I woke up at 7 AM and had breakfast.",
        "sentiment": "Neutral"
    },

    # Travail
    {
        "statement": "I love my job because my colleagues are supportive and friendly.",
        "sentiment": "Positive"
    },
    {
        "statement": "My manager never listens to my suggestions. I hate this work environment.",
        "sentiment": "Negative"
    },
    {
        "statement": "I have a meeting with my manager tomorrow morning.",
        "sentiment": "Neutral"
    },

    # Études et éducation
    {
        "statement": "I passed all my exams! I am so proud of myself.",
        "sentiment": "Positive"
    },
    {
        "statement": "I studied for weeks but still failed the exam. I am disappointed.",
        "sentiment": "Negative"
    },
    {
        "statement": "The university semester starts in September.",
        "sentiment": "Neutral"
    },

    # Sport
    {
        "statement": "What an incredible match! Our team played brilliantly.",
        "sentiment": "Positive"
    },
    {
        "statement": "Our team played terribly and lost again. This is frustrating.",
        "sentiment": "Negative"
    },
    {
        "statement": "The football match starts at 8 PM.",
        "sentiment": "Neutral"
    },

    # Santé
    {
        "statement": "I feel much better today. The treatment is working perfectly.",
        "sentiment": "Positive"
    },
    {
        "statement": "I have been suffering from headaches for several days. It is exhausting.",
        "sentiment": "Negative"
    },
    {
        "statement": "I have a medical appointment next Monday.",
        "sentiment": "Neutral"
    },

    # Technologie et intelligence artificielle
    {
        "statement": "Artificial intelligence is fascinating. It makes learning much easier.",
        "sentiment": "Positive"
    },
    {
        "statement": "This software is incredibly complicated and difficult to understand.",
        "sentiment": "Negative"
    },
    {
        "statement": "Python is a programming language used in machine learning.",
        "sentiment": "Neutral"
    },

    # Voyages et tourisme
    {
        "statement": "Tunisia is a beautiful country. I really enjoyed visiting its beaches.",
        "sentiment": "Positive"
    },
    {
        "statement": "My flight was delayed for six hours. The entire trip was exhausting.",
        "sentiment": "Negative"
    },
    {
        "statement": "I traveled to Paris last summer.",
        "sentiment": "Neutral"
    },

    # Cinéma et divertissement
    {
        "statement": "That movie was fantastic! The story and acting were outstanding.",
        "sentiment": "Positive"
    },
    {
        "statement": "The movie was boring. I regret wasting two hours watching it.",
        "sentiment": "Negative"
    },
    {
        "statement": "The film was released in 2024.",
        "sentiment": "Neutral"
    },

    # Relations sociales
    {
        "statement": "I am lucky to have such amazing friends. They always support me.",
        "sentiment": "Positive"
    },
    {
        "statement": "I feel betrayed because my best friend lied to me.",
        "sentiment": "Negative"
    },
    {
        "statement": "I met a new colleague at work yesterday.",
        "sentiment": "Neutral"
    },

    # Sentiments mixtes et sarcasme
    {
        "statement": "The weather is beautiful, but I am sad because my vacation is over.",
        "sentiment": "Negative"
    },
    {
        "statement": "I was nervous about the interview, but everything went perfectly.",
        "sentiment": "Positive"
    },
    {
        "statement": "Oh great! Another three-hour meeting. Just what I needed!",
        "sentiment": "Negative"
    }
]

few_shot_prompt = FewShotChatMessagePromptTemplate(
    example_prompt=example_prompt,
    examples=examples
)

# ==================== SENTIMENT PROMPT ====================

sentiment_prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    few_shot_prompt,
    (
        "human",
        "Analyze the sentiment of the following text:\n\n{statement}"
    )
])

# ==================== LANGCHAIN CHAIN ====================

sentiment_chain = sentiment_prompt | llm | StrOutputParser()

# ==================== PYDANTIC MODELS ====================

class SentimentRequest(BaseModel):
    statement: str = Field(
        ...,
        min_length=1,
        description="Text to analyze"
    )

class SentimentResponse(BaseModel):
    statement: str
    sentiment: str

# ==================== FASTAPI APP ====================

app = FastAPI(
    title="Sentiment Analysis API",
    description="REST API for sentiment analysis using NVIDIA Nemotron",
    version="1.0.0"
)

# ==================== ANALYZE ENDPOINT ====================

@app.post("/analyze", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):

    try:
        logger.info("Analyzing sentiment...")

        response = await sentiment_chain.ainvoke({
            "statement": request.statement
        })

        sentiment = response.strip().strip('"').strip("'")

        # Validation du résultat
        allowed_sentiments = {"Positive", "Negative", "Neutral"}

        if sentiment.capitalize() not in allowed_sentiments:
            logger.error(f"Invalid model response: {sentiment}")
            raise HTTPException(
                status_code=500,
                detail="The model returned an invalid sentiment."
            )

        sentiment = sentiment.capitalize()

        return SentimentResponse(
            statement=request.statement,
            sentiment=sentiment
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Sentiment analysis failed")

        raise HTTPException(
            status_code=500,
            detail="An error occurred during sentiment analysis."
        )

# ==================== ROOT ENDPOINT ====================

@app.get("/")
async def root():
    return {
        "message": "Sentiment Analysis API is running!"
    }

# ==================== RUN ====================

# uvicorn main:app --host 0.0.0.0 --port 8000 --reload
