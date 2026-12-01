
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI

# 1. Initialiser le LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

# 2. Définir le State
class AgentState(TypedDict):
    question: str
    category: str
    answer: str

# 3. Premier Node : analyser la question
def analyze_question(state: AgentState):

    question = state["question"]

    prompt = f"""
    Analyse cette question :
    {question}

    Réponds uniquement par :
    météo
    général
    """

    result = llm.invoke(prompt)

    return {
        "category": result.content.strip().lower()
    }

# 4. Deuxième Node : répondre à une question météo
def weather_node(state: AgentState):

    question = state["question"]

    # Simulation d'un outil météo
    weather = "Il fait 22°C à Tunis."

    return {
        "answer": weather
    }

# 5. Troisième Node : réponse générale
def general_node(state: AgentState):

    question = state["question"]

    response = llm.invoke(question)

    return {
        "answer": response.content
    }

# 6. Fonction de décision
def route_question(state: AgentState):

    if "météo" in state["category"]:
        return "weather"

    return "general"

# 7. Construire le graphe
graph = StateGraph(AgentState)

# Ajouter les Nodes
graph.add_node("analyze", analyze_question)
graph.add_node("weather", weather_node)
graph.add_node("general", general_node)

# Définir les connexions
graph.add_edge(START, "analyze")

graph.add_conditional_edges(
    "analyze",
    route_question,
    {
        "weather": "weather",
        "general": "general"
    }
)

graph.add_edge("weather", END)
graph.add_edge("general", END)

# 8. Compiler le graphe
app = graph.compile()

# 9. Exécuter
result = app.invoke({
    "question": "Quelle est la météo à Tunis ?",
    "category": "",
    "answer": ""
})

print(result["answer"])
