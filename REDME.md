# AI-CV Matching Interface

## Description

Cette application analyse les CV en PDF, extrait les informations clés (titre, compétences, expérience, éducation) et calcule un score de matching avec une offre d'emploi donnée en utilisant un modèle d'IA (Ollama).

---

## Fonctionnalités

- Extraction automatique des informations d'un CV PDF.
- Analyse et structuration des compétences (hard et soft skills).
- Matching entre CV et poste avec score global et détails par catégorie.
- API REST avec FastAPI pour intégration facile.
- Compatible avec n'importe quelle interface front-end grâce à CORS.

---

## Installation

1. **Cloner le projet**

```bash
git clone <URL_DU_REPO>
cd AI-CV

# Créer un environnement virtuel
python -m venv .venv

# activer l'environnement
.venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'app
python app.py

```
