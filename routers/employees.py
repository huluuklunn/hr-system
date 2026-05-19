from fastapi import APIRouter, Request, Form, Depends, Query, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import or_
from database import get_db
from models import Employee, Department, User, UserRole, ContractType, EmployeeStatus
from auth import get_current_user, hash_password, verify_password
from datetime import date
import os, shutil

router = APIRouter()
templates = Jinja2Templates(directory="templates")

def require_hr(request, db):
    user = get_current_user(request, db)
    if not user: return None, RedirectResponse(url="/login", status_code=302)
    if user.role != UserRole.HR_ADMIN: return None, RedirectResponse(url="/dashboard", status_code=302)
    return user, None

ACTIVE_STATUSES = [EmployeeStatus.ACTIVE, EmployeeStatus.MATERNITY,
                   EmployeeStatus.LONG_LEAVE, EmployeeStatus.CONTRACT]

@router.get("/employees", response_class=HTMLResponse)
async def employees_list(request: Request,
    search: str = Query(default=""), dept: int = Query(default=0),
    status_filter: str = Query(default="active"),
    db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    if user.role != UserRole.HR_ADMIN: return RedirectResponse(url="/dashboard", status_code=302)
    q = db.query(Employee)
    if status_filter == "active":
        q = q.filter(Employee.status.in_(ACTIVE_STATUSES))
    elif status_filter == "resigned":
        q = q.filter(Employee.status == EmployeeStatus.RESIGNED)
    if search:
        q = q.filter(or_(Employee.first_name.contains(search),
                         Employee.last_name.contains(search),
                         Employee.position.contains(search)))
    if dept:
        q = q.filter(Employee.department_id == dept)
    employees = q.order_by(Employee.last_name).all()
    departments = db.query(Department).all()
    return templates.TemplateResponse("employees/list.html", {
        "request": request, "user": user, "employees": employees,
        "departments": departments, "search": search,
        "selected_dept": dept, "status_filter": status_filter,
        "active_count": db.query(Employee).filter(Employee.status.in_(ACTIVE_STATUSES)).count(),
        "resigned_count": db.query(Employee).filter(Employee.status == EmployeeStatus.RESIGNED).count()
    })

@router.get("/employees/new", response_class=HTMLResponse)
async def employee_new(request: Request, db: Session = Depends(get_db)):
    user, redirect = require_hr(request, db)
    if redirect: return redirect
    departments = db.query(Department).all()
    return templates.TemplateResponse("employees/form.html", {
        "request": request, "user": user, "departments": departments,
        "emp": None, "emp_user": None,
        "contract_types": ContractType, "statuses": EmployeeStatus
    })

@router.post("/employees/new")
async def employee_create(request: Request,
    last_name: str = Form(...), first_name: str = Form(...),
    register_number: str = Form(default=""), phone: str = Form(default=""),
    email: str = Form(default=""), department_id: int = Form(default=0),
    position: str = Form(...), hire_date: str = Form(default=""),
    base_salary: float = Form(default=0), contract_type: str = Form(default="Үндсэн"),
    status: str = Form(default="Ажиллаж байгаа"),
    employee_code: str = Form(...), password: str = Form(...),
    role: str = Form(default="EMPLOYEE"), db: Session = Depends(get_db)):
    user, redirect = require_hr(request, db)
    if redirect: return redirect
    if db.query(User).filter(User.employee_code == employee_code).first():
        departments = db.query(Department).all()
        return templates.TemplateResponse("employees/form.html", {
            "request": request, "user": user, "departments": departments,
            "emp": None, "emp_user": None, "contract_types": ContractType,
            "statuses": EmployeeStatus,
            "error": f"'{employee_code}' код аль хэдийн бүртгэлтэй"
        })
    emp = Employee(last_name=last_name, first_name=first_name,
        register_number=register_number or None, phone=phone, email=email,
        department_id=department_id if department_id else None, position=position,
        hire_date=date.fromisoformat(hire_date) if hire_date else None,
        base_salary=base_salary, contract_type=ContractType(contract_type),
        status=EmployeeStatus(status))
    db.add(emp); db.flush()
    db.add(User(employee_code=employee_code, password_hash=hash_password(password),
        role=UserRole(role), employee_id=emp.id))
    db.commit()
    return RedirectResponse(url="/employees", status_code=302)

@router.get("/employees/{emp_id}", response_class=HTMLResponse)
async def employee_detail(emp_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp: return RedirectResponse(url="/employees", status_code=302)
    if user.role == UserRole.EMPLOYEE and user.employee_id != emp_id:
        return RedirectResponse(url="/dashboard", status_code=302)
    emp_user = db.query(User).filter(User.employee_id == emp_id).first()
    return templates.TemplateResponse("employees/detail.html", {
        "request": request, "user": user, "emp": emp, "emp_user": emp_user
    })

@router.get("/employees/{emp_id}/edit", response_class=HTMLResponse)
async def employee_edit(emp_id: int, request: Request, db: Session = Depends(get_db)):
    user, redirect = require_hr(request, db)
    if redirect: return redirect
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    emp_user = db.query(User).filter(User.employee_id == emp_id).first()
    departments = db.query(Department).all()
    return templates.TemplateResponse("employees/form.html", {
        "request": request, "user": user, "emp": emp, "emp_user": emp_user,
        "departments": departments, "contract_types": ContractType, "statuses": EmployeeStatus
    })

@router.post("/employees/{emp_id}/edit")
async def employee_update(emp_id: int, request: Request,
    last_name: str = Form(...), first_name: str = Form(...),
    register_number: str = Form(default=""), phone: str = Form(default=""),
    email: str = Form(default=""), department_id: int = Form(default=0),
    position: str = Form(...), hire_date: str = Form(default=""),
    base_salary: float = Form(default=0), contract_type: str = Form(default="Үндсэн"),
    status: str = Form(default="Ажиллаж байгаа"), db: Session = Depends(get_db)):
    user, redirect = require_hr(request, db)
    if redirect: return redirect
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if emp:
        emp.last_name = last_name; emp.first_name = first_name
        emp.register_number = register_number or None
        emp.phone = phone; emp.email = email
        emp.department_id = department_id if department_id else None
        emp.position = position
        emp.hire_date = date.fromisoformat(hire_date) if hire_date else None
        emp.base_salary = base_salary
        emp.contract_type = ContractType(contract_type)
        emp.status = EmployeeStatus(status)
        db.commit()
    return RedirectResponse(url=f"/employees/{emp_id}", status_code=302)

# ── Өөрийн профайл засах (ажилтан) ──────────────────────────
@router.get("/profile/edit", response_class=HTMLResponse)
async def profile_edit_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    if not user.employee_id: return RedirectResponse(url="/dashboard", status_code=302)
    emp = db.query(Employee).filter(Employee.id == user.employee_id).first()
    success = request.session.pop("profile_success", None)
    error = request.session.pop("profile_error", None)
    return templates.TemplateResponse("profile/edit.html", {
        "request": request, "user": user, "emp": emp,
        "success": success, "error": error
    })

@router.post("/profile/edit")
async def profile_edit_save(request: Request,
    phone: str = Form(default=""),
    email: str = Form(default=""),
    register_number: str = Form(default=""),
    current_password: str = Form(default=""),
    new_password: str = Form(default=""),
    confirm_password: str = Form(default=""),
    photo: UploadFile = File(default=None),
    db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or not user.employee_id:
        return RedirectResponse(url="/login", status_code=302)
    emp = db.query(Employee).filter(Employee.id == user.employee_id).first()
    if not emp:
        return RedirectResponse(url="/dashboard", status_code=302)

    # Регистрийн давхардал шалгах
    if register_number and register_number != emp.register_number:
        existing = db.query(Employee).filter(
            Employee.register_number == register_number,
            Employee.id != emp.id
        ).first()
        if existing:
            request.session["profile_error"] = "Энэ регистрийн дугаар аль хэдийн бүртгэлтэй"
            return RedirectResponse(url="/profile/edit", status_code=302)

    emp.phone = phone
    emp.email = email
    emp.register_number = register_number or emp.register_number

    # Нууц үг солих
    if new_password:
        if not current_password:
            request.session["profile_error"] = "Одоогийн нууц үгийг оруулна уу"
            return RedirectResponse(url="/profile/edit", status_code=302)
        if not verify_password(current_password, user.password_hash):
            request.session["profile_error"] = "Одоогийн нууц үг буруу байна"
            return RedirectResponse(url="/profile/edit", status_code=302)
        if new_password != confirm_password:
            request.session["profile_error"] = "Шинэ нууц үг тохирохгүй байна"
            return RedirectResponse(url="/profile/edit", status_code=302)
        if len(new_password) < 6:
            request.session["profile_error"] = "Нууц үг хамгийн багадаа 6 тэмдэгт байх ёстой"
            return RedirectResponse(url="/profile/edit", status_code=302)
        user.password_hash = hash_password(new_password)

    # Зураг upload
    if photo and photo.filename:
        os.makedirs("uploads/photos", exist_ok=True)
        ext = photo.filename.split(".")[-1].lower()
        if ext in ["jpg", "jpeg", "png", "webp"]:
            dest = f"uploads/photos/emp_{emp.id}.{ext}"
            with open(dest, "wb") as f:
                shutil.copyfileobj(photo.file, f)
            emp.photo_path = dest

    db.commit()
    request.session["profile_success"] = "Мэдээлэл амжилттай хадгалагдлаа"
    return RedirectResponse(url="/profile/edit", status_code=302)

# ── HR: Ажилтны нууц үг шинэчлэх ────────────────────────────
@router.get("/employees/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request, db: Session = Depends(get_db)):
    user, redirect = require_hr(request, db)
    if redirect: return redirect
    employees = db.query(Employee).filter(
        Employee.status.in_(ACTIVE_STATUSES)
    ).order_by(Employee.last_name).all()
    success = request.session.pop("reset_success", None)
    error = request.session.pop("reset_error", None)
    return templates.TemplateResponse("employees/reset_password.html", {
        "request": request, "user": user,
        "employees": employees, "success": success, "error": error
    })

@router.post("/employees/{emp_id}/reset-password")
async def reset_password_submit(emp_id: int, request: Request,
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)):
    user, redirect = require_hr(request, db)
    if redirect: return redirect
    if new_password != confirm_password:
        request.session["reset_error"] = "Нууц үг тохирохгүй байна"
        return RedirectResponse(url="/employees/reset-password", status_code=302)
    if len(new_password) < 6:
        request.session["reset_error"] = "Нууц үг хамгийн багадаа 6 тэмдэгт байх ёстой"
        return RedirectResponse(url="/employees/reset-password", status_code=302)
    emp_user = db.query(User).filter(User.employee_id == emp_id).first()
    if not emp_user:
        request.session["reset_error"] = "Ажилтны нэвтрэх эрх олдсонгүй"
        return RedirectResponse(url="/employees/reset-password", status_code=302)
    emp_user.password_hash = hash_password(new_password)
    db.commit()
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    name = f"{emp.last_name} {emp.first_name}" if emp else "Ажилтан"
    request.session["reset_success"] = f"{name}-ийн нууц үг амжилттай шинэчлэгдлээ"
    return RedirectResponse(url="/employees/reset-password", status_code=302)
