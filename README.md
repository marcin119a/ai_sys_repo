# AI DevOps Agent + Docker RAG

Projekt demonstracyjny łączący trzy komponenty: serwer MCP z metrykami systemowymi, agenta DevOps opartego na OpenAI Agents SDK oraz system RAG do przeszukiwania dokumentacji Docker.

```
workspace/
├── projekt_mcp/      # Serwer MCP (FastMCP) – metryki systemowe
├── projekt_agent/    # Agent DevOps (OpenAI Agents SDK)
└── projekt_rag/      # RAG na dokumentacji Docker (LangGraph + Chroma)
```

---

## projekt_mcp – Serwer MCP

Serwer HTTP kompatybilny z protokołem MCP, wystawiający jedno narzędzie: `status_systemu`.

**Zwracane dane:** platforma systemowa, obciążenie CPU, użycie RAM i dysku, aktualny czas.

### Uruchomienie (Docker)

```bash
cd projekt_mcp
docker build -t mcp-server .
docker run -p 8001:8001 mcp-server
```

Serwer dostępny pod `http://localhost:8001/mcp`.

---

## projekt_agent – Agent DevOps

Dwupoziomowy system agentów zbudowany na [OpenAI Agents SDK](https://github.com/openai/openai-agents-python).

- **DevOpsAgent** – agent główny, przyjmuje polecenia użytkownika i deleguje zadania
- **CPUAgent** – wyspecjalizowany agent monitorujący CPU; korzysta z lokalnego narzędzia `check_cpu` (psutil) oraz serwera MCP

### Konfiguracja

Skopiuj `.env.example` → `.env` i uzupełnij wartości:

```env
OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>
BACKEND=openai                          # lub: vllm
LLM_BASE_URL=https://api.openai.com/v1  # lub URL lokalnego vLLM
MODEL_NAME=gpt-4o-mini
MCP_URL=http://localhost:8001/mcp
```

### Instalacja i uruchomienie

```bash
cd projekt_agent
python -m venv .venv && source .venv/bin/activate
pip install -r req.txt
python main.py
```

> **vLLM:** ustaw `BACKEND=vllm` i `LLM_BASE_URL` na swój endpoint – klucz API zostanie automatycznie zastąpiony wartością `EMPTY`.

---

## projekt_rag – RAG na dokumentacji Docker

Dwa notebooki Jupyter implementujące pipeline RAG z użyciem LangGraph.

### build_index.ipynb

Buduje wektorowy indeks Chroma z datasetu dokumentacji Docker:
1. Pobiera dataset z Kaggle (`martininf1n1ty/docker-docs-rag-dataset`) lub czyta lokalny plik `docker_docs_rag.parquet`
2. Dzieli dokumenty na chunki (400 tokenów, overlap 100) za pomocą `RecursiveCharacterTextSplitter`
3. Tworzy embeddingi modelem `text-embedding-3-small` i zapisuje indeks do katalogu `chroma/`

### workflow.ipynb

Graf LangGraph implementujący adaptive RAG:

```
START → generate_query_or_respond → [tool_call?]
           ↓ tak                          ↓ nie → END
        retrieve                    
           ↓
        grade_documents
           ↓ relevant         ↓ irrelevant
        generate_answer    rewrite_question → generate_query_or_respond
           ↓
          END
```

- **retrieve** – przeszukuje indeks Chroma
- **grade_documents** – LLM ocenia trafność znalezionych fragmentów (`yes`/`no`)
- **rewrite_question** – poprawia pytanie, jeśli dokumenty były nieistotne
- **generate_answer** – generuje odpowiedź po polsku na podstawie kontekstu

Obsługuje tracing przez LangSmith.

### Konfiguracja notebooków

Ustaw zmienne środowiskowe przed uruchomieniem komórek (np. przez `.env` lub `%env` w notebooku):

```
OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>
OPENROUTER_API_KEY=<YOUR_OPENROUTER_API_KEY>   # opcjonalnie
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
LANGSMITH_API_KEY=<YOUR_LANGSMITH_API_KEY>      # opcjonalnie
LANGSMITH_PROJECT=<nazwa projektu>
```

### Uruchomienie notebooków

```bash
cd projekt_rag
pip install jupyter
jupyter notebook
```

Uruchom najpierw `build_index.ipynb` (buduje indeks), potem `workflow.ipynb`.

---

## Zależności

| Komponent       | Kluczowe biblioteki                                      |
|-----------------|----------------------------------------------------------|
| projekt_mcp     | `fastmcp`, `psutil`                                      |
| projekt_agent   | `openai-agents`, `openai`, `pydantic-settings`, `psutil` |
| projekt_rag     | `langchain`, `langgraph`, `langchain-chroma`, `openai`   |

---

## Bezpieczeństwo

Plik `.env` oraz katalogi `.venv/`, `chroma/`, `*.parquet` są wykluczone z repozytorium przez `.gitignore`. Nigdy nie commituj plików zawierających klucze API.
