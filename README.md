# ai-research

# FrontEnd: React

    - cd frontend
    - npm i
    - npm start

# Backend:Express

    - cd backend
    - create a file `secrets.js` with OpenAI key as a secret:
        module.exports = {
            apiKey: "API_KEY",
        };
    - npm i
    - npm run start:server

# Backend:Python

    - cd backend_py
    - create a file `.env` with GeminiAI projectID `PROJECT_ID` as a secret:
        PROJECT_ID=[GOOGLE_CLOUD_PROJECT_NAME]
    - Ensure the Gemini platform (formerly Vertex AI) API is enabled in `API & Services`
    - Sign in to Google Cloud: gcloud auth application-default login
    - python -m venv .venv (needs Python 3.11+)
    - .venv\Scripts\python -m pip install -r requirements.txt
    - .venv\Scripts\python manage.py runserver 4010
