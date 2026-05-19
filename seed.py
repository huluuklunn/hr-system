"""
Анхны өгөгдөл суулгах скрипт
python seed.py гэж ажиллуулна
"""
from database import SessionLocal, engine
import models
from models import User, Employee, Department, UserRole, ContractType, EmployeeStatus
from auth import hash_password
from datetime import date

models.Base.metadata.create_all(bind=engine)
db = SessionLocal()
print("🔧 Өгөгдлийн сан үүсгэж байна...")

depts = ["Мэдээллийн хэлтэс","Агуулгын хэлтэс","Маркетингийн хэлтэс","Техникийн хэлтэс","Санхүүгийн хэлтэс","Хүний нөөцийн хэлтэс","Борлуулалтын хэлтэс","Захиргааны хэлтэс"]
dept_objs = {}
for name in depts:
    existing = db.query(Department).filter(Department.name == name).first()
    if not existing:
        d = Department(name=name); db.add(d); db.flush(); dept_objs[name] = d
    else:
        dept_objs[name] = existing
print(f"  ✅ {len(depts)} хэлтэс")

def add_user(last, first, code, pwd, role, dept_name, pos, sal, hire_str):
    if db.query(User).filter(User.employee_code == code).first():
        return
    emp = Employee(last_name=last, first_name=first, department_id=dept_objs[dept_name].id,
        position=pos, hire_date=date.fromisoformat(hire_str), base_salary=sal,
        contract_type=ContractType.FULL_TIME, status=EmployeeStatus.ACTIVE)
    db.add(emp); db.flush()
    db.add(User(employee_code=code, password_hash=hash_password(pwd), role=UserRole(role), employee_id=emp.id))

add_user("Батсүрэн","Болормаа","HR001","hr1234","HR_ADMIN","Хүний нөөцийн хэлтэс","Хүний нөөцийн менежер",2500000,"2020-01-15")
print("  ✅ HR Admin: HR001 / hr1234")
add_user("Дорж","Энхбаяр","ACC001","acc1234","EMPLOYEE","Санхүүгийн хэлтэс","Нягтлан бодогч",2000000,"2021-03-01")
print("  ✅ Нягтлан: ACC001 / acc1234")
add_user("Ганбаатар","Тэмүүжин","EMP001","emp1234","EMPLOYEE","Мэдээллийн хэлтэс","Мэдээч",1800000,"2022-06-01")
add_user("Оюунчимэг","Сарантуяа","EMP002","emp2234","EMPLOYEE","Агуулгын хэлтэс","Найруулагч",2000000,"2019-09-15")
add_user("Мөнхбаяр","Батболд","EMP003","emp3234","EMPLOYEE","Техникийн хэлтэс","Камерчин",1900000,"2021-01-10")
add_user("Алтанзул","Дэлгэрмаа","EMP004","emp4234","EMPLOYEE","Маркетингийн хэлтэс","Маркетингийн менежер",2200000,"2020-04-20")
print("  ✅ 4 жишээ ажилтан (EMP001-EMP004)")

db.commit(); db.close()
print("\n🎉 Бэлэн боллоо!")
print("="*40)
print("  HR Админ:  HR001  /  hr1234")
print("  Нягтлан:   ACC001 /  acc1234")
print("  Ажилтан:   EMP001 /  emp1234")
print("="*40)
print("\n🚀 Сервер асаах:")
print("  uvicorn main:app --reload --port 8000")
