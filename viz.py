
import sqlite3
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from langchain_core.tools import tool


# Chemins du projet
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "accidents.db"
ASSETS_DIR = BASE_DIR / "assets"


@tool
def make_dashboard() -> str:
    """
    Crée un dashboard interactif contenant deux graphiques :
    les accidents par département et les accidents par mois.
    Enregistre le dashboard au format HTML dans le dossier assets.
    """

    try:
        # Vérifier que la base existe
        if not DB_PATH.exists():
            return f"Erreur : base de données introuvable : {DB_PATH}"

        # Lire les données depuis SQLite
        conn = sqlite3.connect(DB_PATH)

        try:
            # Accidents par département
            df_dep = __import__("pandas").read_sql_query(
                """
                SELECT dep, COUNT(*) AS nombre_accidents
                FROM accidents
                GROUP BY dep
                ORDER BY nombre_accidents DESC
                LIMIT 15
                """,
                conn
            )

            # Accidents par mois
            df_mois = __import__("pandas").read_sql_query(
                """
                SELECT mois, COUNT(*) AS nombre_accidents
                FROM accidents
                GROUP BY mois
                ORDER BY mois
                """,
                conn
            )
        finally:
            conn.close()

        # Noms des mois
        mois_fr = {
            1: "Janvier", 2: "Février", 3: "Mars",
            4: "Avril", 5: "Mai", 6: "Juin",
            7: "Juillet", 8: "Août", 9: "Septembre",
            10: "Octobre", 11: "Novembre", 12: "Décembre"
        }

        df_mois["nom_mois"] = df_mois["mois"].map(mois_fr)

        # Créer une figure avec deux graphiques
        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=(
                "Top 15 des départements",
                "Accidents par mois"
            )
        )

        # Graphique 1 : départements
        fig.add_trace(
            go.Bar(
                x=df_dep["dep"].astype(str),
                y=df_dep["nombre_accidents"],
                name="Accidents par département"
            ),
            row=1,
            col=1
        )

        # Graphique 2 : mois
        fig.add_trace(
            go.Bar(
                x=df_mois["nom_mois"],
                y=df_mois["nombre_accidents"],
                name="Accidents par mois"
            ),
            row=1,
            col=2
        )

        # Mise en forme
        fig.update_layout(
            title_text="Dashboard des accidents corporels - 2024",
            height=550,
            showlegend=False,
            template="plotly_white"
        )

        fig.update_xaxes(title_text="Département", row=1, col=1)
        fig.update_yaxes(title_text="Nombre d'accidents", row=1, col=1)

        fig.update_xaxes(title_text="Mois", row=1, col=2)
        fig.update_yaxes(title_text="Nombre d'accidents", row=1, col=2)

        # Créer le dossier assets s'il n'existe pas
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)

        # Enregistrer le dashboard
        output_path = ASSETS_DIR / "dashboard.html"
        fig.write_html(str(output_path))

        # Résumé du dashboard
        total = int(df_dep["nombre_accidents"].sum())

        return (
            f"Dashboard créé avec succès !\n"
            f"Fichier : {output_path}\n"
            f"Nombre de graphiques : 2\n"
            f"Départements affichés : {len(df_dep)}\n"
            f"Mois affichés : {len(df_mois)}\n"
            f"Total des accidents dans les 15 départements affichés : {total}"
        )

    except Exception as e:
        return f"Erreur lors de la création du dashboard : {e}"
