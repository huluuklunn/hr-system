from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import GeneralRequest, RequestType, RequestStatus, Employee, User, UserRole
from auth import get_current_user
from datetime import date, datetime

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/requests", response_class=HTMLResponse)
async def requests_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    if user.role == UserRole.HR_ADMIN:
        reqs = db.query(GeneralRequest).order_by(GeneralRequest.created_at.desc()).all()
    else:
        reqs = db.query(GeneralRequest).filter(
            GeneralRequest.employee_id == user.employee_id
        ).order_by(GeneralRequest.created_at.desc()).all()
    return templates.TemplateResponse("requests/list.html", {
        "request": request, "user": user, "reqs": reqs,
        "request_types": RequestType, "request_statuses": RequestStatus
    })

@router.get("/requests/new", response_class=HTMLResponse)
async def request_new_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    emp = db.query(Employee).filter(Employee.id == user.employee_id).first() if user.employee_id else None
    error = request.session.pop("req_error", None)
    return templates.TemplateResponse("requests/new.html", {
        "request": request, "user": user, "employee": emp,
        "request_types": RequestType, "error": error
    })

@router.post("/requests/new")
async def request_submit(request: Request,
    request_type: str = Form(...),
    title: str = Form(...),
    description: str = Form(default=""),
    start_date: str = Form(default=""),
    end_date: str = Form(default=""),
    db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or not user.employee_id:
        return RedirectResponse(url="/dashboard", status_code=302)
    start = date.fromisoformat(start_date) if start_date else None
    end = date.fromisoformat(end_date) if end_date else None
    gr = GeneralRequest(
        employee_id=user.employee_id,
        request_type=RequestType(request_type),
        title=title,
        description=description,
        start_date=start,
        end_date=end,
        status=RequestStatus.PENDING
    )
    db.add(gr)
    db.commit()
    return RedirectResponse(url="/requests", status_code=302)

@router.post("/requests/{req_id}/approve")
async def request_approve(req_id: int, request: Request,
    review_note: str = Form(default=""), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN:
        return RedirectResponse(url="/login", status_code=302)
    gr = db.query(GeneralRequest).filter(GeneralRequest.id == req_id).first()
    if gr:
        gr.status = RequestStatus.APPROVED
        gr.reviewed_by = user.id
        gr.reviewed_at = datetime.utcnow()
        gr.review_note = review_note
        db.commit()
    return RedirectResponse(url="/requests", status_code=302)

@router.post("/requests/{req_id}/reject")
async def request_reject(req_id: int, request: Request,
    review_note: str = Form(default=""), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN:
        return RedirectResponse(url="/login", status_code=302)
    gr = db.query(GeneralRequest).filter(GeneralRequest.id == req_id).first()
    if gr:
        gr.status = RequestStatus.REJECTED
        gr.reviewed_by = user.id
        gr.reviewed_at = datetime.utcnow()
        gr.review_note = review_note
        db.commit()
    return RedirectResponse(url="/requests", status_code=302)

@router.post("/requests/{req_id}/progress")
async def request_in_progress(req_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN:
        return RedirectResponse(url="/login", status_code=302)
    gr = db.query(GeneralRequest).filter(GeneralRequest.id == req_id).first()
    if gr:
        gr.status = RequestStatus.IN_PROGRESS
        gr.reviewed_by = user.id
        gr.reviewed_at = datetime.utcnow()
        db.commit()
    return RedirectResponse(url="/requests", status_code=302)
