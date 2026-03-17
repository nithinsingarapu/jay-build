# Jay — Product Review Agent

Terminal-based Product Review Agent for the JAY product intelligence platform. Uses **Groq** (fast inference, free tier), **DuckDuckGo** search, and **Rich** for the UI. No paid APIs.

## Directory structure (current)

```
JAY/
└── backend/
    ├── .env              # GROQ_API_KEY and optional GROQ_MODEL (put your key here)
    ├── .venv/             # Use this virtualenv when running the agent
    └── review_agent/
        ├── main.py
        ├── config.py      # Loads .env from backend/ first, then review_agent/, then cwd
        ├── agent/
        └── requirements.txt
```

## Setup

1. **Get a free Groq API key** from [Groq Console](https://console.groq.com/keys).

2. **Create or edit `.env` in the `backend/` folder** (not inside `review_agent/`):
   ```
   GROQ_API_KEY=your_key_here
   GROQ_MODEL=llama-3.1-8b-instant
   ```
   Config loads `backend/.env` first when you run from `backend/review_agent/`.

3. **Use the backend venv and install dependencies:**
   ```bash
   cd backend
   .venv\Scripts\activate    # Windows
   pip install -r review_agent/requirements.txt
   ```

4. **Run the agent from `backend/review_agent/`:**
   ```bash
   cd review_agent
   python main.py
   ```
   So: activate `backend/.venv`, then `cd backend/review_agent` and run `python main.py`. Env vars are read from `backend/.env`.

## Usage

- At the prompt, enter a product name (e.g. `CeraVe Moisturizing Cream`).
- The agent will search the web, fetch review pages, analyze with Groq, and display a structured report.
- Type `quit` or press Ctrl+C to exit.

## Stack (free only)

| Component   | Choice                |
|------------|------------------------|
| Language   | Python 3.10+           |
| AI         | Groq (`groq` — e.g. llama-3.1-8b-instant) |
| Search     | `ddgs` (DuckDuckGo, no API key) |
| HTTP       | `httpx` + `BeautifulSoup4` |
| Terminal UI| `rich`                 |
| Config     | `python-dotenv`        |
| Validation | `pydantic` v2          |

## Project layout

```
backend/review_agent/
├── main.py           # Entry point, REPL loop
├── config.py         # Env vars (loads backend/.env first)
├── agent/
│   ├── searcher.py   # ddgs (DuckDuckGo) + page fetching
│   ├── analyzer.py   # Groq + prompt + JSON parsing
│   ├── schema.py     # Pydantic models
│   └── renderer.py   # Rich terminal output
├── requirements.txt
├── .env.example
└── README.md
```

This is the first module of a larger product intelligence platform; the code is modular so you can add a REST API, database, or comparison mode later.
