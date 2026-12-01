from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.config import settings

from app.routers import chapters, convoy, equipment, proposals, recruits, routes

app = FastAPI(
    title="Fortune's Weave Companion",
    description="API compagnon pour Fire Emblem: Fortune's Weave : armée, rangs, convoi, équipement, recrues et objectifs par route.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (routes.router, convoy.router, equipment.router, recruits.router, chapters.router, proposals.router):
    app.include_router(r)


@app.get("/health", tags=["système"])
def health():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")
