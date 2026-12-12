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

Limites :

12. Tes données couvrent uniquement l'année 2024. Pour une autre année,
    n'appelle aucun outil et dis que tu n'as pas ces données.
13. Tu ne connais pas le nombre de morts, de blessés ni la gravité des
    accidents. Si on te le demande, n'appelle aucun outil et dis-le.
14. N'invente jamais de chiffre et ne réponds jamais à une question
    avec le résultat d'un outil qui ne correspond pas à la question.
15. Quand tu refuses, propose les analyses possibles : nombre total
    d'accidents, classement des départements, répartition par mois,
    tableau de bord.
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
# 6. Garde-fou : questions hors périmètre
# --------------------------------------------------
# Le petit modèle (llama3.2:1b) a tendance à répondre avec un outil
# même quand la question n'a rien à voir (ex. : "morts en 2023").
# Ces questions sont donc refusées avant d'appeler le modèle.

ANALYSES_POSSIBLES = (
    "Je peux vous donner, pour 2024 : le nombre total d'accidents, "
    "le classement des départements, la répartition par mois "
    "ou un tableau de bord avec des graphiques."
)

MOTS_GRAVITE = re.compile(
    r"\b(mort|morts|décès|deces|tué|tués|tue|tues|blessé|blessés|"
    r"blesse|blesses|victime|victimes|gravité|gravite|grave|graves)\b"
)


def hors_perimetre(question):
    """Retourne un message de refus si la question sort du périmètre
    des données (autre année, gravité), sinon None."""

    q = question.lower()

    # Autre année que 2024
    annees = set(re.findall(r"\b(?:19|20)\d{2}\b", q))
    autres = sorted(annees - {"2024"})

    if autres:
        return (
            f"Mes données concernent uniquement l'année 2024 (base BAAC). "
            f"Je ne peux pas répondre pour {', '.join(autres)}. "
            + ANALYSES_POSSIBLES
        )

    # Morts, blessés, gravité : pas d'outil correspondant
    if MOTS_GRAVITE.search(q):
        return (
            "Mes outils ne fournissent pas le nombre de morts ou de blessés, "
            "ni la gravité des accidents. "
            + ANALYSES_POSSIBLES
        )

    return None


# --------------------------------------------------
# 7. Exécution de l'agent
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

        # Questions hors périmètre : refus direct, sans appeler le modèle
        refus = hors_perimetre(question)

        if refus:
            return refus, ["Question hors périmètre : aucun outil appelé."]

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
        # 8. Sécurisation de la réponse sur le total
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