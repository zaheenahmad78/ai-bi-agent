from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app.routers import auth, query

# Tables auto-create (production mein Alembic use karein)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Business Intelligence Agent",
    description="Natural language se business data analyze karein",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
   allow_origins=["http://localhost:3000", "http://localhost:5173", "http://localhost:5174", "https://ai-bi-agent-gamma.vercel.app"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(query.router)

@app.get("/")
def root():
    return {"message": "AI BI Agent API running", "docs": "/docs"}