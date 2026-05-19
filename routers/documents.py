import os, re
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import Employee, DocumentTemplate, GeneratedDocument, DocumentType, UserRole, Department
from auth import get_current_user
from datetime import date, datetime
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

router = APIRouter()
templates = Jinja2Templates(directory="templates")

def fill_template(content: str, data: dict) -> str:
    for k, v in data.items():
        content = content.replace("{{" + k + "}}", str(v) if v else "")
    return content

def generate_docx(content: str, filename: str) -> str:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    sec = doc.sections[0]
    sec.left_margin = Inches(1.2); sec.right_margin = Inches(1.0)
    sec.top_margin = Inches(1.0); sec.bottom_margin = Inches(1.0)
    for line in content.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        if line.strip().startswith("##"):
            r = p.add_run(line.replace("##", "").strip()); r.bold = True; r.font.size = Pt(14)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.strip().startswith("#"):
            r = p.add_run(line.replace("#", "").strip()); r.bold = True; r.font.size = Pt(13)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.add_run(line)
    path = f"uploads/documents/{filename}"
    doc.save(path)
    return path

def require_hr(request, db):
    user = get_current_user(request, db)
    if not user: return None, RedirectResponse(url="/login", status_code=302)
    if user.role != UserRole.HR_ADMIN: return None, RedirectResponse(url="/dashboard", status_code=302)
    return user, None

# ── Templates ──
@router.get("/templates", response_class=HTMLResponse)
async def template_list(request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    return templates.TemplateResponse("documents/templates_manage.html", {"request": request, "user": user, "tmpl_list": db.query(DocumentTemplate).order_by(DocumentTemplate.created_at.desc()).all(), "doc_types": DocumentType})

@router.post("/templates/new")
async def template_create(request: Request, name: str = Form(...), doc_type: str = Form(...), language: str = Form(default="mn"), content: str = Form(...), description: str = Form(default=""), db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    db.add(DocumentTemplate(name=name, doc_type=DocumentType(doc_type), language=language, content=content, description=description, created_by=user.id))
    db.commit()
    return RedirectResponse(url="/templates", status_code=302)

@router.get("/templates/{tmpl_id}/edit", response_class=HTMLResponse)
async def template_edit(tmpl_id: int, request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    tmpl = db.query(DocumentTemplate).filter(DocumentTemplate.id == tmpl_id).first()
    return templates.TemplateResponse("documents/template_edit.html", {"request": request, "user": user, "tmpl": tmpl, "doc_types": DocumentType})

@router.post("/templates/{tmpl_id}/edit")
async def template_update(tmpl_id: int, request: Request, name: str = Form(...), doc_type: str = Form(...), language: str = Form(default="mn"), content: str = Form(...), description: str = Form(default=""), db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    tmpl = db.query(DocumentTemplate).filter(DocumentTemplate.id == tmpl_id).first()
    if tmpl:
        tmpl.name = name; tmpl.doc_type = DocumentType(doc_type); tmpl.language = language
        tmpl.content = content; tmpl.description = description; tmpl.updated_at = datetime.utcnow()
        db.commit()
    return RedirectResponse(url="/templates", status_code=302)

@router.post("/templates/{tmpl_id}/delete")
async def template_delete(tmpl_id: int, request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    tmpl = db.query(DocumentTemplate).filter(DocumentTemplate.id == tmpl_id).first()
    if tmpl: db.delete(tmpl); db.commit()
    return RedirectResponse(url="/templates", status_code=302)

# ── Salary Cert ──
@router.get("/documents/salary-cert", response_class=HTMLResponse)
async def salary_cert_page(request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    emps = db.query(Employee).order_by(Employee.last_name).all()
    tmpl_list = db.query(DocumentTemplate).filter(DocumentTemplate.doc_type == DocumentType.SALARY_CERT, DocumentTemplate.is_active == True).all()
    recent = db.query(GeneratedDocument).filter(GeneratedDocument.doc_type == DocumentType.SALARY_CERT).order_by(GeneratedDocument.created_at.desc()).limit(10).all()
    return templates.TemplateResponse("documents/salary_cert.html", {"request": request, "user": user, "employees": emps, "templates": tmpl_list, "recent": recent})

@router.post("/documents/salary-cert/generate")
async def salary_cert_generate(request: Request,
    employee_id: int = Form(...), template_id: int = Form(default=0),
    doc_number: str = Form(default=""), salary_override: str = Form(default=""),
    purpose: str = Form(default=""), language: str = Form(default="mn"),
    issuer_name: str = Form(default=""), issuer_position: str = Form(default=""),
    company_name: str = Form(default=""), db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp: return RedirectResponse(url="/documents/salary-cert", status_code=302)
    salary = salary_override or (f"{emp.base_salary:,.0f}" if emp.base_salary else "")
    today = date.today()
    data = {"doc_number": doc_number, "today": today.strftime("%Y оны %m дугаар сарын %d"), "today_short": today.strftime("%Y-%m-%d"),
        "employee_lastname": emp.last_name, "employee_firstname": emp.first_name,
        "employee_fullname": f"{emp.last_name} {emp.first_name}", "position": emp.position,
        "department": emp.department.name if emp.department else "",
        "hire_date": emp.hire_date.strftime("%Y оны %m дугаар сарын %d") if emp.hire_date else "",
        "salary": salary, "purpose": purpose, "company_name": company_name,
        "issuer_name": issuer_name, "issuer_position": issuer_position}
    if template_id:
        tmpl = db.query(DocumentTemplate).filter(DocumentTemplate.id == template_id).first()
        content = fill_template(tmpl.content, data) if tmpl else _default_salary(data, language)
    else:
        content = _default_salary(data, language)
    filename = f"salary_{emp.last_name}_{today.strftime('%Y%m%d')}.docx"
    file_path = generate_docx(content, filename)
    gdoc = GeneratedDocument(doc_type=DocumentType.SALARY_CERT, employee_id=emp.id,
        title=f"Цалингийн тодорхойлолт - {emp.last_name} {emp.first_name}",
        doc_number=doc_number, content=content, file_path=file_path, created_by=user.id)
    db.add(gdoc); db.commit(); db.refresh(gdoc)
    return RedirectResponse(url=f"/documents/preview/{gdoc.id}", status_code=302)

def _default_salary(d, lang):
    if lang == "en":
        return f"""# SALARY CERTIFICATE\n\nDate: {d['today_short']}\nReference No: {d['doc_number']}\n\nThis is to certify that {d['employee_lastname']} {d['employee_firstname']} is employed at {d['company_name']} as {d['position']}{(' in ' + d['department'] + ' department') if d['department'] else ''} since {d['hire_date']}.\n\nTheir monthly gross salary is {d['salary']} MNT.\n\nThis certificate is issued for the purpose of {d['purpose']}.\n\nSincerely,\n\n{d['issuer_name']}\n{d['issuer_position']}\n{d['company_name']}"""
    return f"""# ЦАЛИНГИЙН ТОДОРХОЙЛОЛТ\n\nДугаар: {d['doc_number']}\nОгноо: {d['today']}\n\n{d['employee_lastname']} {d['employee_firstname']} нь {d['company_name']}-д{(' ' + d['department'] + '-д') if d['department'] else ''} {d['position']}-аар{(', ' + d['hire_date'] + '-аас') if d['hire_date'] else ''} ажиллаж байгаа бөгөөд сарын үндсэн цалин нь {d['salary']} төгрөг байна.\n\nТус тодорхойлолтыг {d['purpose']}-д зориулан олгов.\n\n{d['issuer_name']}\n{d['issuer_position']}\n{d['company_name']}"""

# ── JD ──
@router.get("/documents/jd", response_class=HTMLResponse)
async def jd_page(request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    depts = db.query(Department).all()
    tmpl_list = db.query(DocumentTemplate).filter(DocumentTemplate.doc_type == DocumentType.JD, DocumentTemplate.is_active == True).all()
    recent = db.query(GeneratedDocument).filter(GeneratedDocument.doc_type == DocumentType.JD).order_by(GeneratedDocument.created_at.desc()).limit(10).all()
    return templates.TemplateResponse("documents/jd.html", {"request": request, "user": user, "departments": depts, "templates": tmpl_list, "recent": recent})

@router.post("/documents/jd/generate")
async def jd_generate(request: Request, job_title: str = Form(...), department: str = Form(default=""),
    level: str = Form(default=""), positions_count: int = Form(default=1),
    responsibilities: str = Form(default=""), requirements: str = Form(default=""),
    salary_range: str = Form(default=""), benefits: str = Form(default=""),
    template_id: int = Form(default=0), db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    today = date.today()
    data = {"job_title": job_title, "department": department, "level": level, "positions_count": str(positions_count),
        "responsibilities": responsibilities, "requirements": requirements,
        "salary_range": salary_range or "Тохиролцоно", "benefits": benefits, "today": today.strftime("%Y-%m-%d")}
    if template_id:
        tmpl = db.query(DocumentTemplate).filter(DocumentTemplate.id == template_id).first()
        content = fill_template(tmpl.content, data) if tmpl else _default_jd(data)
    else:
        content = _default_jd(data)
    filename = f"jd_{job_title}_{today.strftime('%Y%m%d')}.docx"
    file_path = generate_docx(content, filename)
    gdoc = GeneratedDocument(doc_type=DocumentType.JD, title=f"Ажлын байрны тодорхойлолт - {job_title}", content=content, file_path=file_path, created_by=user.id)
    db.add(gdoc); db.commit(); db.refresh(gdoc)
    return RedirectResponse(url=f"/documents/preview/{gdoc.id}", status_code=302)

def _default_jd(d):
    return f"""# АЖЛЫН БАЙРНЫ ТОДОРХОЙЛОЛТ\n\n## {d['job_title']}\n\nХэлтэс: {d['department']}\nТүвшин: {d['level']}\nНийт орон тоо: {d['positions_count']}\nБоловсруулсан огноо: {d['today']}\n\n## Үндсэн үүрэг хариуцлага\n\n{d['responsibilities']}\n\n## Тавигдах шаардлага\n\n{d['requirements']}\n\n## Цалин, нөхцөл\n\nЦалингийн хүрээ: {d['salary_range']}\n{('Нэмэлт нөхцөл: ' + d['benefits']) if d['benefits'] else ''}"""

# ── Letters ──
@router.get("/documents/letters", response_class=HTMLResponse)
async def letters_page(request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    emps = db.query(Employee).order_by(Employee.last_name).all()
    order_types = [t for t in DocumentType if t not in [DocumentType.SALARY_CERT, DocumentType.JD]]
    tmpl_list = db.query(DocumentTemplate).filter(DocumentTemplate.doc_type.in_(order_types), DocumentTemplate.is_active == True).all()
    recent = db.query(GeneratedDocument).filter(GeneratedDocument.doc_type.in_(order_types)).order_by(GeneratedDocument.created_at.desc()).limit(10).all()
    return templates.TemplateResponse("documents/letters.html", {"request": request, "user": user, "employees": emps, "order_types": order_types, "templates": tmpl_list, "recent": recent})

@router.post("/documents/letters/generate")
async def letters_generate(request: Request, doc_type: str = Form(...), employee_id: int = Form(default=0),
    doc_number: str = Form(default=""), subject: str = Form(default=""),
    content_text: str = Form(default=""), director_name: str = Form(default=""),
    director_position: str = Form(default=""), company_name: str = Form(default=""),
    template_id: int = Form(default=0), db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    today = date.today()
    emp = db.query(Employee).filter(Employee.id == employee_id).first() if employee_id else None
    data = {"doc_number": doc_number, "today": today.strftime("%Y оны %m дугаар сарын %d"),
        "today_short": today.strftime("%Y-%m-%d"), "subject": subject, "content": content_text,
        "director_name": director_name, "director_position": director_position, "company_name": company_name,
        "employee_lastname": emp.last_name if emp else "", "employee_firstname": emp.first_name if emp else "",
        "employee_fullname": f"{emp.last_name} {emp.first_name}" if emp else "",
        "position": emp.position if emp else "", "department": emp.department.name if emp and emp.department else ""}
    if template_id:
        tmpl = db.query(DocumentTemplate).filter(DocumentTemplate.id == template_id).first()
        content = fill_template(tmpl.content, data) if tmpl else _default_order(data)
    else:
        content = _default_order(data)
    safe_name = re.sub(r"[^\w]", "_", subject or doc_type)[:30]
    filename = f"order_{safe_name}_{today.strftime('%Y%m%d')}.docx"
    file_path = generate_docx(content, filename)
    gdoc = GeneratedDocument(doc_type=DocumentType(doc_type), employee_id=emp.id if emp else None,
        title=subject or doc_type, doc_number=doc_number, content=content, file_path=file_path, created_by=user.id)
    db.add(gdoc); db.commit(); db.refresh(gdoc)
    return RedirectResponse(url=f"/documents/preview/{gdoc.id}", status_code=302)

def _default_order(d):
    return f"""# ТУШААЛ\n\nДугаар: {d['doc_number']}\nОгноо: {d['today']}\n\n## {d['subject']}\n\n{d['content']}\n\n{d['director_name']}\n{d['director_position']}\n{d['company_name']}"""

# ── Preview & Download ──
@router.get("/documents/preview/{doc_id}", response_class=HTMLResponse)
async def doc_preview(doc_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    gdoc = db.query(GeneratedDocument).filter(GeneratedDocument.id == doc_id).first()
    if not gdoc: return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("documents/preview.html", {"request": request, "user": user, "gdoc": gdoc})

@router.get("/documents/download/{doc_id}")
async def doc_download(doc_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user: return RedirectResponse(url="/login", status_code=302)
    gdoc = db.query(GeneratedDocument).filter(GeneratedDocument.id == doc_id).first()
    if not gdoc or not gdoc.file_path: return RedirectResponse(url="/dashboard", status_code=302)
    return FileResponse(path=gdoc.file_path, filename=os.path.basename(gdoc.file_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

@router.get("/documents/archive", response_class=HTMLResponse)
async def archive(request: Request, db: Session = Depends(get_db)):
    user, r = require_hr(request, db)
    if r: return r
    docs = db.query(GeneratedDocument).order_by(GeneratedDocument.created_at.desc()).all()
    return templates.TemplateResponse("documents/archive.html", {"request": request, "user": user, "docs": docs})
