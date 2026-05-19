from fastapi import APIRouter, Request, Form, Depends, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import Policy, UserRole
from auth import get_current_user
from datetime import datetime
import os, shutil

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/policy", response_class=HTMLResponse)
async def policy_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    policies = db.query(Policy).filter(Policy.is_active == True).order_by(Policy.created_at.desc()).all()
    return templates.TemplateResponse("policy/list.html", {
        "request": request, "user": user, "policies": policies
    })

@router.post("/policy/add")
async def policy_add(request: Request,
    title: str = Form(...),
    category: str = Form(default="Ерөнхий"),
    content: str = Form(default=""),
    file: UploadFile = File(default=None),
    db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN:
        return RedirectResponse(url="/login", status_code=302)
    file_path = ""
    if file and file.filename:
        os.makedirs("uploads/policies", exist_ok=True)
        dest = f"uploads/policies/{file.filename}"
        with open(dest, "wb") as f:
            shutil.copyfileobj(file.file, f)
        file_path = dest
    db.add(Policy(title=title, category=category, content=content, file_path=file_path))
    db.commit()
    return RedirectResponse(url="/policy", status_code=302)

@router.post("/policy/{pol_id}/delete")
async def policy_delete(pol_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN:
        return RedirectResponse(url="/login", status_code=302)
    p = db.query(Policy).filter(Policy.id == pol_id).first()
    if p:
        p.is_active = False
        db.commit()
    return RedirectResponse(url="/policy", status_code=302)
