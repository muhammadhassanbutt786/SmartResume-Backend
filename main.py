from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import Base, engine
from app.api.routes import users, resume, analyze, recommend, auth

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="SmartResume AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(resume.router)
app.include_router(analyze.router)
app.include_router(recommend.router)


@app.get("/health")
def health():
    return {"status": "ok"}
