
import sys
from pathlib import Path

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage, ToolMessage

from viz import make_dashboard


# --------------------------------------------------
# 1. Chemins du projet
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
MCP_SERVER_PATH = BASE_DIR / "mcp_accidents_server.py"


# --------------------------------------------------
# 2. Modèle IA : Llama 3.2:1b avec Ollama
# --------------------------------------------------

model = ChatOpenAI(
    model="llama3.2:1b",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0
)


# --------------------------------------------------
# 3. Mémoire des conversations
# --------------------------------------------------

memory = MemorySaver()


# --------------------------------------------------
# 4. Instructions données à l'agent
# --------------------------------------------------

SYSTEM_PROMPT = """
Tu es un assistant spécialisé dans l'analyse des accidents
corporels de la circulation en France pour l'année 2024.

Tu disposes de trois outils MCP pour interroger la base SQLite :
- get_total_accidents
- get_accidents_by_department
- get_accidents_by_month

Tu disposes également de l'outil LangChain :
- make_dashboard

Règles à respecter :

1. Comprends la question avant de choisir tes outils.

2. Pour une question sur le nombre total d'accidents,
   utilise get_total_accidents.

3. Pour une question sur les départements,
   utilise get_accidents_by_department.

4. Pour une question sur les mois,
   utilise get_accidents_by_month.

5. Si plusieurs analyses sont demandées, appelle les outils
   de données nécessaires avant de rédiger ta réponse.

6. Si l'utilisateur demande un graphique ou un tableau de bord,
   appelle make_dashboard après les outils de données nécessaires.

7. N'invente jamais de chiffres, de résultats ou de statistiques.
   Utilise uniquement les résultats réellement retournés par les outils.

8. Si les données nécessaires ne sont pas disponibles,
   explique clairement cette limite.

9. Réponds en français, de manière claire et pédagogique.

10. Précise que les données concernent l'année 2024.
"""


# --------------------------------------------------
# 5. Connexion au serveur MCP et création de l'agent
# --------------------------------------------------

_agent = None


async def get_agent():
    global _agent

    if _agent is not None:
        return _agent

    print("1. Création du client MCP...")

    client = MultiServerMCPClient(
        {
            "accidents": {
                "transport": "stdio",
                "command": sys.executable,
                "args": [str(MCP_SERVER_PATH)],
            }
        }
    )

    print("2. Récupération des outils MCP...")

    mcp_tools = await client.get_tools()

    print("3. Outils MCP récupérés :")
    for tool in mcp_tools:
        print("-", tool.name)

    # Ajout de l'outil LangChain local
    tools = mcp_tools + [make_dashboard]

    print("4. Création de l'agent ReAct...")

    _agent = create_react_agent(
        model=model,
        tools=tools,
        prompt=SYSTEM_PROMPT,
        checkpointer=memory
    )

    print("5. Agent créé avec succès !")

    return _agent


# --------------------------------------------------
# 6. Exécution de l'agent
# --------------------------------------------------

async def run_agent(question, thread_id):
    """
    Exécute l'agent sur une question.

    Paramètres :
    - question : question posée par l'utilisateur
    - thread_id : identifiant de la conversation

    Retourne :
    - reponse : réponse finale de l'agent
    - etapes : liste des outils appelés et de leurs résultats
    """

    etapes = []

    try:
        # Récupération de l'agent
        agent = await get_agent()

        # Identifiant de la conversation
        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        print("6. Exécution de l'agent...")

        # Exécution
        resultat = await agent.ainvoke(
            {
                "messages": [
                    {"role": "user", "content": question}
                ]
            },
            config=config
        )

        reponse = "Aucune réponse générée."

        # Récupération de la réponse et des étapes
        for message in resultat["messages"]:

            if isinstance(message, AIMessage):

                for appel in message.tool_calls:
                    etapes.append(
                        f"Appel de l'outil : {appel['name']} "
                        f"avec les arguments {appel['args']}"
                    )

                if not message.tool_calls and message.content:
                    reponse = message.content

            elif isinstance(message, ToolMessage):
                etapes.append(
                    f"Résultat de l'outil {message.name} : "
                    f"{message.content}"
                )

        return reponse, etapes

    except Exception as e:
        erreur = (
            f"Erreur lors de l'exécution de l'agent : "
            f"{type(e).__name__} : {e}"
        )

        print(erreur)

        return erreur, etapes
