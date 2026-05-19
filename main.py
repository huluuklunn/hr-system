import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv
from database import engine
import models

load_dotenv()
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="HR System", docs_url=None, redoc_url=None)
app.add_middleware(SessionMiddleware,
    secret_key=os.getenv("SECRET_KEY", "hr-secret-2025"),
    max_age=86400)

for d in ["uploads/templates","uploads/documents","uploads/photos","uploads/policies","static/css","static/img"]:
    os.makedirs(d, exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

from routers import auth, dashboard, employees, documents, leave, chatbot, requests, policy
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(employees.router)
app.include_router(documents.router)
app.include_router(leave.router)
app.include_router(chatbot.router)
app.include_router(requests.router)
app.include_router(policy.router)

@app.get("/")
async def root():
    return RedirectResponse(url="/login")
