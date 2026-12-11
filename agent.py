
import sys
import re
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

Tu disposes des outils suivants :

- get_total_accidents : nombre total d'accidents.
- get_accidents_by_department : classement des départements.
- get_accidents_by_month : répartition mensuelle.
- get_top_months : classement des cinq mois ayant le plus d'accidents.
- make_dashboard : création d'un tableau de bord avec des graphiques.

Règles de sélection des outils :

1. Pour connaître le nombre total d'accidents, utilise uniquement
   get_total_accidents.

2. Pour connaître les départements ayant le plus d'accidents,
   utilise get_accidents_by_department.

3. Pour connaître les cinq mois ayant le plus d'accidents,
   utilise get_top_months.

4. Pour connaître la répartition de tous les mois,
   utilise get_accidents_by_month.

5. Utilise make_dashboard uniquement si l'utilisateur demande
   explicitement un tableau de bord ou des graphiques.

6. N'appelle pas plusieurs outils si un seul suffit.

Règles de réponse :

7. Utilise uniquement les résultats retournés par les outils.
8. Ne modifie jamais les nombres retournés.
9. Ne transforme jamais un résultat positif en phrase négative.
10. Réponds en français, de manière claire et pédagogique.
11. Précise que les données concernent l'année 2024.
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
    - reponse : réponse finale
    - etapes : liste des outils appelés et de leurs résultats
    """

    etapes = []

    try:

        # Récupération de l'agent
        agent = await get_agent()

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        print("6. Exécution de l'agent...")

        resultat = await agent.ainvoke(
            {
                "messages": [
                    {"role": "user", "content": question}
                ]
            },
            config=config
        )

        reponse = "Aucune réponse générée."

        # Récupération des étapes et de la réponse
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

        # --------------------------------------------------
        # 7. Sécurisation de la réponse sur le total
        # --------------------------------------------------

        question_normalisee = question.lower().strip()

        demande_total = (
            "combien" in question_normalisee
            and "accident" in question_normalisee
            and (
                "total" in question_normalisee
                or "en 2024" in question_normalisee
            )
            and not any(
                mot in question_normalisee
                for mot in ["département", "mois", "heure", "jour"]
            )
        )

        if demande_total:

            # Récupération directe du résultat SQL via l'outil MCP
            from mcp_accidents_server import get_total_accidents

            resultat_total = get_total_accidents()

            # Extraction du nombre retourné
            nombres = re.findall(r"\d+", resultat_total)

            if nombres:
                total = int(nombres[-1])

                reponse = (
                    f"En 2024, {total:,}".replace(",", " ")
                    + " accidents corporels ont été enregistrés."
                )

        return reponse, etapes

    except Exception as e:

        erreur = (
            f"Erreur lors de l'exécution de l'agent : "
            f"{type(e).__name__} : {e}"
        )

        print(erreur)

        return erreur, etapes
