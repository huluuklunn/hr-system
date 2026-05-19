from fastapi import APIRouter, Request, Form, Depends, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import LeaveRequest, Employee, User, UserRole, LeaveType, LeaveStatus
from auth import get_current_user
from datetime import date, datetime

router = APIRouter()
templates = Jinja2Templates(directory="templates")

def calc_entitled_days(hire_date):
    if not hire_date: return {"base": 15, "extra": 0, "total": 15, "years": 0}
    years = (date.today() - hire_date).days // 365
    extra = 12 if years >= 20 else 9 if years >= 15 else 6 if years >= 10 else 3 if years >= 5 else 0
    return {"base": 15, "extra": extra, "total": 15 + extra, "years": years}

@router.get("/leave", response_class=HTMLResponse)
async def leave_list(request: Request, status_filter: str = Query(default=""), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    if user.role == UserRole.HR_ADMIN:
        q = db.query(LeaveRequest)
        if status_filter:
            q = q.filter(LeaveRequest.status == LeaveStatus(status_filter))
        requests = q.order_by(LeaveRequest.created_at.desc()).all()
    else:
        requests = db.query(LeaveRequest).filter(LeaveRequest.employee_id == user.employee_id).order_by(LeaveRequest.created_at.desc()).all()
    return templates.TemplateResponse("leave/list.html", {"request": request, "user": user, "requests": requests, "leave_statuses": LeaveStatus, "status_filter": status_filter})

@router.get("/leave/request", response_class=HTMLResponse)
async def leave_request_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    emp = db.query(Employee).filter(Employee.id == user.employee_id).first() if user.employee_id else None
    leave_info = {}
    if emp:
        leave_info = calc_entitled_days(emp.hire_date)
        used = sum(r.days for r in db.query(LeaveRequest).filter(LeaveRequest.employee_id == emp.id, LeaveRequest.status == LeaveStatus.APPROVED, LeaveRequest.leave_type == LeaveType.ANNUAL).all())
        leave_info["used"] = used
        leave_info["remaining"] = max(0, leave_info["total"] - used)
    error = request.session.pop("leave_error", None)
    return templates.TemplateResponse("leave/request.html", {"request": request, "user": user, "employee": emp, "leave_info": leave_info, "leave_types": LeaveType, "error": error})

@router.post("/leave/request")
async def leave_request_submit(request: Request, leave_type: str = Form(...),
    start_date: str = Form(...), end_date: str = Form(...), reason: str = Form(default=""), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or not user.employee_id: return RedirectResponse(url="/dashboard", status_code=302)
    start = date.fromisoformat(start_date); end = date.fromisoformat(end_date)
    if end < start:
        request.session["leave_error"] = "Дуусах огноо эхлэх огноооос өмнө байж болохгүй"
        return RedirectResponse(url="/leave/request", status_code=302)
    days = (end - start).days + 1
    db.add(LeaveRequest(employee_id=user.employee_id, leave_type=LeaveType(leave_type), start_date=start, end_date=end, days=days, reason=reason, status=LeaveStatus.PENDING))
    db.commit()
    return RedirectResponse(url="/leave", status_code=302)

@router.post("/leave/{leave_id}/approve")
async def leave_approve(leave_id: int, request: Request, review_note: str = Form(default=""), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN: return RedirectResponse(url="/login", status_code=302)
    lr = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if lr:
        lr.status = LeaveStatus.APPROVED; lr.reviewed_by = user.id; lr.reviewed_at = datetime.utcnow(); lr.review_note = review_note
        db.commit()
    return RedirectResponse(url="/leave", status_code=302)

@router.post("/leave/{leave_id}/reject")
async def leave_reject(leave_id: int, request: Request, review_note: str = Form(default=""), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != UserRole.HR_ADMIN: return RedirectResponse(url="/login", status_code=302)
    lr = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if lr:
        lr.status = LeaveStatus.REJECTED; lr.reviewed_by = user.id; lr.reviewed_at = datetime.utcnow(); lr.review_note = review_note
        db.commit()
    return RedirectResponse(url="/leave", status_code=302)

@router.get("/leave/calculator", response_class=HTMLResponse)
async def leave_calculator(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse("leave/calculator.html", {"request": request, "user": user})
