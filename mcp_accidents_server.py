
import sqlite3
from pathlib import Path
from mcp.server.fastmcp import FastMCP

MOIS_FR = {
    1: "Janvier",
    2: "Février",
    3: "Mars",
    4: "Avril",
    5: "Mai",
    6: "Juin",
    7: "Juillet",
    8: "Août",
    9: "Septembre",
    10: "Octobre",
    11: "Novembre",
    12: "Décembre"
}

# Création du serveur MCP
mcp = FastMCP("Assistant-Accidents")

# Chemin de la base de données
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "accidents.db"


# Fonction de connexion à la base
def get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError("Base de données introuvable.")

    return sqlite3.connect(DB_PATH)


# OUTIL 1 : Nombre total d'accidents
@mcp.tool()
def get_total_accidents() -> str:
    """Retourne le nombre total d'accidents corporels en 2024."""

    conn = get_connection()
    try:
        resultat = conn.execute(
            "SELECT COUNT(*) FROM accidents"
        ).fetchone()

        return f"Nombre total d'accidents en 2024 : {resultat[0]}"
    except Exception as e:
        return f"Erreur : {e}"
    finally:
        conn.close()


# OUTIL 2 : Accidents par département
@mcp.tool()
def get_accidents_by_department() -> str:
    """Retourne les 15 départements ayant le plus d'accidents."""

    conn = get_connection()
    try:
        resultats = conn.execute("""
            SELECT dep, COUNT(*) AS nombre
            FROM accidents
            GROUP BY dep
            ORDER BY nombre DESC
            LIMIT 15
        """).fetchall()

        return "\n".join(
            f"Département {dep} : {nombre} accidents"
            for dep, nombre in resultats
        )
    except Exception as e:
        return f"Erreur : {e}"
    finally:
        conn.close()


# OUTIL 3 : Accidents par mois
@mcp.tool()
def get_accidents_by_month() -> str:
    """Retourne le nombre d'accidents pour chaque mois de 2024."""

    conn = get_connection()
    try:
        resultats = conn.execute("""
            SELECT mois, COUNT(*) AS nombre
            FROM accidents
            GROUP BY mois
            ORDER BY mois
        """).fetchall()

        return "\n".join(
            f"Mois {mois} : {nombre} accidents"
            for mois, nombre in resultats
        )
    except Exception as e:
        return f"Erreur : {e}"
    finally:
        conn.close()


@mcp.tool()
def get_top_months() -> str:
    """
    Retourne les 5 mois de 2024 ayant enregistré
    le plus grand nombre d'accidents, classés
    du plus élevé au plus faible.
    """
    conn = get_connection()

    try:
        resultats = conn.execute("""
            SELECT mois, COUNT(*) AS nombre
            FROM accidents
            GROUP BY mois
            ORDER BY nombre DESC
            LIMIT 5
        """).fetchall()

        lignes = []

        for rang, (mois, nombre) in enumerate(resultats, start=1):
            nom_mois = MOIS_FR.get(mois, str(mois))

            lignes.append(
                f"{rang}. {nom_mois} : {nombre} accidents"
            )

        return (
            "Classement SQL des 5 mois ayant le plus "
            "d'accidents en 2024 :\n"
            + "\n".join(lignes)
        )

    except Exception as e:
        return f"Erreur lors du classement des mois : {e}"

    finally:
        conn.close()



# Lancement du serveur
if __name__ == "__main__":
    mcp.run()
