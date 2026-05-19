"""
Шинэчлэлийн скрипт — шинэ хүснэгтүүд үүсгэх, 
одоо байгаа өгөгдлийг шинэчлэх
python seed_update.py гэж ажиллуулна
"""
from database import SessionLocal, engine
import models
from models import Policy, UserRole, User

# Шинэ хүснэгтүүд үүсгэх
models.Base.metadata.create_all(bind=engine)
print("✅ Шинэ хүснэгтүүд үүслээ (general_requests, policies)")

db = SessionLocal()

# Нягтлангийн эрхийг хасах (UserRole.ACCOUNTANT байхгүй болсон)
# ACC001 хэрэглэгчийн эрхийг EMPLOYEE болгох
try:
    acc_user = db.query(User).filter(User.employee_code == "ACC001").first()
    if acc_user:
        # ACCOUNTANT эрхийг EMPLOYEE-д шилжүүлэх
        from sqlalchemy import text
        db.execute(text("UPDATE users SET role = 'EMPLOYEE' WHERE employee_code = 'ACC001'"))
        db.commit()
        print("✅ ACC001 хэрэглэгчийн эрхийг EMPLOYEE болгов")
    else:
        print("ℹ️  ACC001 олдсонгүй")
except Exception as e:
    print(f"⚠️  ACC001 шинэчлэхэд алдаа: {e}")
    db.rollback()

# Анхны журам оруулах
existing_policy = db.query(Policy).first()
if not existing_policy:
    db.add(Policy(
        title="Хөдөлмөрийн харилцаа зохицуулах журам",
        category="Хөдөлмөрийн харилцаа",
        content="""НЭГ. ЗОРИЛГО
Энэхүү журам нь байгууллагын хөдөлмөрийн харилцааг зохицуулах, ажилтан болон ажил олгогчийн эрх, үүргийг тодорхойлох зорилготой.

ХОЁР. АЖИЛД ОРОХ ЖУРАМ
2.1. Ажилд орохдоо дараах материалыг бүрдүүлнэ:
- Иргэний үнэмлэхний хуулбар
- Боловсролын дипломын хуулбар
- 3x4 хэмжээтэй зураг 2 хувь
- Нийгмийн даатгалын дэвтэр

2.2. Туршилтын хугацаа 3 сар хүртэл байна.

ГУРАВ. АЖЛЫН ЦАГ
3.1. Ажлын цаг: 09:00-18:00 (Даваа-Баасан)
3.2. Цайны цаг: 13:00-14:00
3.3. Илүү цагийн нэмэгдэл: үндсэн цалингийн 1.5 дахин

ДӨРӨВ. ЭЭЛЖИЙН АМРАЛТ
4.1. Ажилд ороод 6 сар болсны дараа авах эрхтэй
4.2. Амралтын хэмжээ хөдөлмөрийн хуулийн 79-р зүйлийн дагуу тооцогдоно

ТАВ. ЦАЛИН ХӨЛС
5.1. Цалинг сарын 25-нд олгоно
5.2. НДШ, ХААОАТ хуулийн дагуу суутгана

ЗУРГАА. САХИЛГЫН ДҮРэМ
6.1. Ажлын байранд тогтоосон цагт ирж, явна
6.2. Ажлын байрны дотоод журмыг чандлан биелүүлнэ
6.3. Зөрчил гаргасан тохиолдолд сахилгын арга хэмжээ авна""",
        is_active=True
    ))
    db.commit()
    print("✅ Анхны журам оруулав: 'Хөдөлмөрийн харилцаа зохицуулах журам'")
else:
    print("ℹ️  Журам аль хэдийн байна")

db.close()
print("\n🎉 Шинэчлэл дууслаа!")
print("Дараа нь сервераа дахин асаана уу:")
print("  uvicorn main:app --reload --port 8000")
