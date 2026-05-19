from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import (Employee, LeaveRequest, GeneralRequest, GeneratedDocument,
                    User, UserRole, EmployeeStatus, LeaveStatus, RequestStatus)
from auth import get_current_user
from datetime import date

router = APIRouter()
templates = Jinja2Templates(directory="templates")

ACTIVE_STATUSES = [EmployeeStatus.ACTIVE, EmployeeStatus.MATERNITY,
                   EmployeeStatus.LONG_LEAVE, EmployeeStatus.CONTRACT]

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    ctx = {"request": request, "user": user, "today": date.today()}

    if user.role == UserRole.HR_ADMIN:
        ctx["total_employees"] = db.query(Employee).filter(
            Employee.status.in_(ACTIVE_STATUSES)).count()
        # Хүлээгдэж буй хүсэлтүүдын нийт тоо
        pending_general = db.query(GeneralRequest).filter(
            GeneralRequest.status == RequestStatus.PENDING).count()
        pending_leave = db.query(LeaveRequest).filter(
            LeaveRequest.status == LeaveStatus.PENDING).count()
        ctx["pending_requests"] = pending_general + pending_leave
        ctx["total_docs"] = db.query(GeneratedDocument).count()
        ctx["total_users"] = db.query(User).filter(User.is_active == True).count()
        # Сүүлийн хүсэлтүүд
        ctx["recent_general_reqs"] = db.query(GeneralRequest).order_by(
            GeneralRequest.created_at.desc()).limit(5).all()
        ctx["recent_leaves"] = db.query(LeaveRequest).order_by(
            LeaveRequest.created_at.desc()).limit(3).all()
        ctx["recent_docs"] = db.query(GeneratedDocument).order_by(
            GeneratedDocument.created_at.desc()).limit(5).all()

    elif user.role == UserRole.EMPLOYEE and user.employee_id:
        emp = db.query(Employee).filter(Employee.id == user.employee_id).first()
        ctx["employee"] = emp
        # Ажилтны хүсэлтүүд
        ctx["my_requests"] = db.query(GeneralRequest).filter(
            GeneralRequest.employee_id == user.employee_id
        ).order_by(GeneralRequest.created_at.desc()).limit(5).all()
        ctx["my_pending"] = db.query(GeneralRequest).filter(
            GeneralRequest.employee_id == user.employee_id,
            GeneralRequest.status == RequestStatus.PENDING
        ).count()
        ctx["my_approved"] = db.query(GeneralRequest).filter(
            GeneralRequest.employee_id == user.employee_id,
            GeneralRequest.status == RequestStatus.APPROVED
        ).count()

    return templates.TemplateResponse("dashboard/main.html", ctx)
