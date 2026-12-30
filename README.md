# BriefReady — beginner-friendly website starter

BriefReady turns a pasted client request into a draft project brief.

## What is included
- Home page and responsive workspace
- Demo login and sign-up screens
- Project request input
- Confirmed / Unclear / Missing analysis
- Original request shown alongside the analysis
- Editable project brief and client questions
- Deliverables checklist and copy buttons
- Saved analyses in this browser
- Optional real LLM analysis through the backend

## Important notes
1. **Demo authentication only:** this starter stores a demo account/session in browser local storage. It is not secure authentication and must not be used for real user accounts or sensitive client data.
2. **Demo analysis without an API key:** the app uses a basic local demonstration analyzer. It is not an AI agent and may miss context.
3. **Real AI mode:** add an OpenAI API key to `.env` and restart the server. The backend then sends the request to the configured LLM. API usage may incur charges. Keep the key on the server; never put it in frontend JavaScript.
4. The model output is still a draft. Users must verify it with the client.

## Run on Windows 11

### 1. Install Python
Install Python 3.10 or newer from https://www.python.org/downloads/ and select **Add Python to PATH** during installation.

### 2. Open the project
Extract the ZIP file. Open the `BriefReady` folder in VS Code.

### 3. Open the terminal in VS Code
Choose **Terminal → New Terminal** and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation, use Command Prompt in VS Code and run:

```cmd
.venv\Scripts\activate.bat
```

### 4. Optional: enable real AI analysis
- Rename `.env.example` to `.env`.
- Add your API key after `OPENAI_API_KEY=`.
- Keep `.env` private. Do not upload it to GitHub.
- You can change `OPENAI_MODEL` if your API account supports another model.

Without an API key, you can still run and test the demo workflow.

### 5. Start the website

```powershell
py -m uvicorn app.main:app --reload
```

Open this address in your browser:

http://127.0.0.1:8000

## Main project files
- `app/main.py` — backend and optional LLM integration
- `app/static/index.html` — page structure
- `app/static/styles.css` — visual design
- `app/static/app.js` — interactions and demo mode

## Before a public hackathon demo
Replace demo authentication with a proper authentication provider such as Supabase Auth, add database-backed user-specific storage and access policies, configure HTTPS, and test the deployed backend. Do not use browser local storage for private client documents.
