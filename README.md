# 🚦 RouteSafe AI — Assistant intelligent d'analyse des accidents de la circulation
lien github : https://github.com/Hayat08/RouteSafe-AI-Assistant-intelligent-d-analyse-des-accidents-de-la-circulation.git
## 1. Présentation du projet

**RouteSafe AI** est un assistant conversationnel permettant d'explorer et d'analyser les données ouvertes des accidents corporels de la circulation routière en France.

L'objectif est de permettre aux utilisateurs d'interroger les données en langage naturel, d'obtenir des réponses statistiques et de visualiser les résultats sous forme de graphiques interactifs.

L'assistant s'appuie sur un agent intelligent utilisant **LangGraph**, connecté à des outils d'analyse exposés par un serveur **MCP (Model Context Protocol)**.

Le projet utilise les données BAAC (*Bases de données annuelles des accidents corporels de la circulation routière*) pour l'année 2024.

## 2. Objectifs

- Faciliter l'accès aux données ouvertes sur les accidents de la circulation.
- Permettre l'interrogation des données en langage naturel.
- Automatiser les analyses statistiques grâce à un agent intelligent.
- Générer des visualisations interactives pour faciliter l'interprétation des résultats.
- Conserver le contexte des échanges pour permettre des questions complémentaires.

## 3. Jeu de données

Le projet utilise les données officielles BAAC publiées sur la plateforme data.gouv.fr.

- **Source :** [Bases de données annuelles des accidents corporels de la circulation routière (2005-2025)](https://www.data.gouv.fr/datasets/bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025)
- **Année étudiée :** 2024
- **Fichier utilisé :** `caract-2024.csv`
- **Nombre d'enregistrements :** 54 402
- **Format :** CSV
- **Licence :** Licence Ouverte / Open Licence

Le fichier contient notamment des informations sur :
- La date et l'heure de l'accident.
- Le département et la commune.
- Les conditions de luminosité et atmosphériques.
- Les caractéristiques de localisation.
- Les coordonnées géographiques.

### Prétraitement

Un travail de nettoyage et de préparation a été réalisé avec Pandas :
- Conversion des coordonnées géographiques en valeurs numériques.
- Création d'une colonne contenant la date de l'accident.
- Extraction de l'heure à partir de la variable `hrmn`.
- Identification du jour de la semaine.
- Vérification des valeurs manquantes et des doublons.

Les données préparées sont ensuite stockées dans une base de données SQLite (`accidents.db`) pour faciliter les interrogations SQL.

**Limite :** bien que la source couvre plusieurs années, la version actuelle du projet analyse uniquement les données de 2024. Elle ne permet donc pas encore d'étudier l'évolution des accidents sur plusieurs années.

## 4. Architecture du projet

Le projet repose sur plusieurs composants complémentaires :

1. **Interface Streamlit :** permet à l'utilisateur de poser des questions et de consulter les résultats.
2. **Agent LangGraph (ReAct) :** interprète les questions, sélectionne les outils appropriés et construit les réponses.
3. **Modèle de langage Ollama :** utilise Llama 3.2 1B pour comprendre les demandes et générer les réponses.
4. **Serveur MCP :** expose les fonctionnalités d'analyse des données à l'agent.
5. **Base SQLite :** stocke les données des accidents et permet leur interrogation avec SQL.
6. **Module Plotly :** génère un dashboard interactif contenant des visualisations statistiques.

### Schéma général

```text
                    UTILISATEUR
                         |
                         v
                  INTERFACE STREAMLIT
                         |
                         v
                 AGENT LANGGRAPH
                    (ReAct)
                         |
              +----------+----------+
              |                     |
              v                     v
         OLLAMA                 MEMORYSAVER
       Llama 3.2 1B          Historique/contexte
              |
              v
       SERVEUR MCP
              |
              v
       OUTILS D'ANALYSE SQL
              |
              v
          SQLITE
       accidents.db

              |
              v
       MODULE VIZ.PY
           PLOTLY
              |
              v
       DASHBOARD HTML
              |
              v
        STREAMLIT
```

## 5. Fonctionnalités

### Assistant conversationnel

L'utilisateur peut poser des questions en langage naturel, par exemple :

- Combien d'accidents corporels ont été enregistrés en 2024 ?
- Quels sont les départements ayant enregistré le plus d'accidents ?
- Quels sont les mois avec le plus grand nombre d'accidents ?
- À quelle heure les accidents sont-ils les plus fréquents ?
- Quel est le jour de la semaine qui enregistre le plus d'accidents ?

L'agent analyse la demande et utilise les outils nécessaires pour récupérer les informations depuis la base de données.

### Outils MCP

Le serveur `mcp_accidents_server.py` expose notamment les outils suivants :

| Outil | Description |
|---|---|
| `get_total_accidents` | Retourne le nombre total d'accidents en 2024. |
| `get_accidents_by_department` | Classe les 15 départements ayant le plus d'accidents. |
| `get_accidents_by_month` | Retourne le nombre d'accidents par mois. |
| `get_top_months` | Retourne les cinq mois ayant enregistré le plus d'accidents. |

### Visualisations interactives

Le module `viz.py` utilise Plotly pour générer un dashboard HTML contenant deux graphiques interactifs :

- Répartition des accidents par département.
- Répartition des accidents par mois.

Le dashboard est enregistré dans le dossier `assets/` et peut être consulté directement depuis l'interface Streamlit.

### Mémoire conversationnelle

L'agent utilise `MemorySaver` pour conserver le contexte des conversations et permettre à l'utilisateur de poser des questions complémentaires sans devoir répéter toutes les informations.

## 6. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Langage principal |
| Pandas | Nettoyage et manipulation des données |
| SQLite | Stockage et interrogation des données |
| FastMCP (SDK MCP) | Création du serveur MCP |
| LangChain | Intégration du modèle et des outils |
| LangGraph | Orchestration de l'agent ReAct |
| Ollama | Exécution locale du modèle de langage |
| Llama 3.2 1B | Modèle de langage |
| Plotly | Visualisations interactives |
| Streamlit | Interface utilisateur |

## 7. Structure du projet

```text
assistant-analyse-donnees/
│
├── data/
│   ├── caract-2024.csv
│   └── accidents.db
│
├── notebooks/
│   └── 01_exploration.ipynb
│
├── assets/
│   ├── dashboard.html
│   └── architecture.png
│
├── mcp_accidents_server.py
├── viz.py
├── agent.py
├── app.py
│
├── requirements.txt
├── README.md
├── SOURCE.md
└── .gitignore
```

## 8. Installation et configuration

### Prérequis

- Python 3.10 ou une version compatible avec les dépendances du projet.
- Ollama installé.
- Git.
- Le jeu de données BAAC 2024.

### Étape 1 — Cloner le dépôt

```bash
git clone https://github.com/Hayat08/RouteSafe-AI-Assistant-intelligent-d-analyse-des-accidents-de-la-circulation.git
cd RouteSafe-AI-Assistant-intelligent-d-analyse-des-accidents-de-la-circulation
```

### Étape 2 — Créer un environnement virtuel

Sous Windows :

```bash
python -m venv venv
venv\Scripts\activate
```

Sous Linux ou macOS :

```bash
python3 -m venv venv
source venv/bin/activate
```

### Étape 3 — Installer les dépendances

```bash
pip install -r requirements.txt
```

### Étape 4 — Installer le modèle Ollama

Télécharger le modèle utilisé par l'agent :

```bash
ollama pull llama3.2:1b
```

Vérifier son installation :

```bash
ollama list
```

### Étape 5 — Préparer les données

Placer le fichier `caract-2024.csv` dans le dossier `data/`.

Le notebook `notebooks/01_exploration.ipynb` contient les étapes d'exploration, de nettoyage et de préparation des données.

La base SQLite `accidents.db` doit également être présente dans le dossier `data/`.

## 9. Lancement de l'application

### Étape 1 — Démarrer Ollama

Si le service Ollama n'est pas déjà actif :

```bash
ollama serve
```

### Étape 2 — Lancer l'interface Streamlit

Depuis le dossier racine du projet :

```bash
python -m streamlit run app.py
```

L'application est accessible depuis le navigateur à l'adresse :

```text
http://localhost:8501
```

L'agent se connecte automatiquement au serveur MCP configuré dans `agent.py` à l'aide de `MultiServerMCPClient`.

## 10. Tests et validation

Le projet a été testé à travers plusieurs étapes :

- Vérification du chargement et du nettoyage des données.
- Vérification du nombre total d'accidents dans SQLite.
- Test individuel des outils MCP.
- Test de l'agent sur des questions simples et des questions nécessitant plusieurs outils.
- Test des questions complémentaires pour vérifier la mémoire conversationnelle.
- Génération et affichage du dashboard Plotly.
- Vérification de l'intégration dans l'interface Streamlit.

## 11. Limites et perspectives d'amélioration

Plusieurs améliorations peuvent être envisagées :

- Intégrer plusieurs années de données pour analyser l'évolution temporelle des accidents.
- Ajouter des visualisations géographiques à partir des coordonnées GPS.
- Enrichir les outils MCP avec de nouvelles analyses statistiques.
- Améliorer la sélection des outils par l'agent.
- Ajouter des indicateurs de comparaison entre départements et périodes.
- Améliorer la précision des réponses et la gestion des questions ambiguës.

## 12. Auteur

**Hayat Koroghli**

Mini-projet : Assistant d'analyse de données ouvertes  
Thématique : Intelligence artificielle, agents conversationnels et analyse de données.

---

*Projet académique réalisé dans le cadre de l'étude des agents IA, de LangGraph et du Model Context Protocol (MCP).* 