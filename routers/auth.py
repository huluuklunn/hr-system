from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import User
from auth import verify_password, login_user, logout_user, get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, db: Session = Depends(get_db)):
    if get_current_user(request, db):
        return RedirectResponse(url="/dashboard", status_code=302)
    error = request.session.pop("login_error", None)
    return templates.TemplateResponse("login.html", {"request": request, "error": error})

@router.post("/login")
async def login_post(request: Request, employee_code: str = Form(...),
                     password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.employee_code == employee_code, User.is_active == True).first()
    if not user or not verify_password(password, user.password_hash):
        request.session["login_error"] = "Ажилтны код эсвэл нууц үг буруу байна"
        return RedirectResponse(url="/login", status_code=302)
    login_user(request, user)
    return RedirectResponse(url="/dashboard", status_code=302)

@router.get("/logout")
async def logout(request: Request):
    logout_user(request)
    return RedirectResponse(url="/login", status_code=302)
