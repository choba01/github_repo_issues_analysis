# ui_server.py
import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llama_index.core import Settings
from llama_index.core.agent import ReActAgent
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.perplexity import Perplexity
from llama_index.llms.openai import OpenAI

from prompts import context
from github_methods.issues_engine import create_issues_tool

load_dotenv()

app = FastAPI(title="Issues Analyzer UI", docs_url="/docs")

# Serve static files if you later add assets (css/js)
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

class QueryIn(BaseModel):
    provider: str  # "openai" | "perplexity"
    prompt: str

class QueryOut(BaseModel):
    result: str

def make_llm(provider: str):
    p = (provider or "").strip().lower()
    if p == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY missing in .env")
        return OpenAI(api_key=key, model="gpt-4o-mini", temperature=0.2)
    elif p == "perplexity":
        key = os.getenv("PERPLEXITY_API_KEY")
        if not key:
            raise ValueError("PERPLEXITY_API_KEY missing in .env")
        return Perplexity(api_key=key, model="sonar", temperature=0.2)
    else:
        raise ValueError("provider must be 'openai' or 'perplexity'")

def make_agent(provider: str):
    llm = make_llm(provider)
    Settings.llm = llm
    Settings.embed_model = HuggingFaceEmbedding("sentence-transformers/all-MiniLM-L6-v2")
    issues_tool = create_issues_tool(llm)
    agent = ReActAgent.from_tools(
        [issues_tool],
        llm=llm,
        verbose=False,
        context=context,
        
    )
    return agent

@app.post("/api/query", response_model=QueryOut)
def query2(q: QueryIn):
    try:
        agent = make_agent(q.provider)
        res = agent.query(q.prompt)
        return QueryOut(result=str(res))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Serve index.html as the root page
@app.get("/")
def root_page():
    index_path = Path(__file__).parent / "index.html"
    if not index_path.exists():
        return {"error": "index.html not found. Place it next to ui_server.py."}
    return FileResponse(str(index_path))
