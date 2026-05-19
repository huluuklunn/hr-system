import os
import re
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models import ChatMessage, Employee, User
from auth import get_current_user
from datetime import datetime

router = APIRouter()
templates = Jinja2Templates(directory="templates")

COMPANY_KNOWLEDGE = """
════════════════════════════════════════════════════════
ШХӨДӨЛМӨРИЙН ДОТООД ЖУРАМ (Ж-ЗХНГ-01-03)
2022 оны 01 дүгээр сарын 01-ний өдрөөс хүчин төгөлдөр
════════════════════════════════════════════════════════

▌ АЖИЛД ОРОХ ЖУРАМ (6.3.1)
• Туршилтын хугацаа: 3 сар хүртэл
• Туршилтын хугацаанд аль аль тал гэрээг цуцлах эрхтэй

▌ АЖЛЫН ЦАГ
• Өдөрт 8 цаг, 7 хоногт 40 цаг
• Илүү цаг: 1.5x; сард 10ц, жилд 144ц хэтрэхгүй
• Шөнийн ажил (22:00-06:00): +30% нэмэгдэл
• Нийтийн амралт: 2x нэмэгдэл

▌ ЭЭЛЖИЙН АМРАЛТ (79-р зүйл)
• Эрх үүсэх: 6 сарын дараа анх удаагаа
• 0-5 жил: 15 өдөр
• 5-10 жил: 18 өдөр (+3)
• 10-15 жил: 21 өдөр (+6)
• 15-20 жил: 24 өдөр (+9)
• 20+ жил: 27 өдөр (+12)
• Амралтын цалин урьдчилан олгоно

▌ ЦАЛИН
• Сард 1-2 удаа олгоно
• НДШ: ажилтан 10%, ажил олгогч 11.5%
• ХААОАТ: 10 саяас доош 10%, дээш 20%

▌ ЧӨЛӨОНИЙ ТӨРЛҮҮД
• Өвчний чөлөо: эмчийн тодорхойлолтоор
• Жирэмслэлт: 120 хоног (олон хүүхэд: 140 хоног)
• Хүүхэд асрах: 3 жил хүртэл, цалингүй
• Гэрлэх: 3 хоног цалинтай
• Гэр бүл нас барсан: 3 хоног цалинтай

▌ САХИЛГЫН ШИЙТГЭЛ (6.5)
1. Хаалттай сануулах
2. Нийт ажилтанд зарлах
3. Цалин 3 сар хүртэл 20%-иар бууруулах
4. Албан тушаал бууруулах
5. Ажлаас халах
• Зөрчлөөс 6 сар / илрүүлснээс 1 сарын дотор шийтгэнэ
• Нэг зөрчилд давхар шийтгэл ногдуулахгүй

▌ АЖЛААС ГАРАХ (6.7)
• Өөрийн хүсэлтээр: 30 хоногийн өмнө HR-д бичгээр
• Тараалт (ажил олгогч санаачилсан): жил тутамд 1 сарын дундаж цалин

▌ АЖИЛТНЫ ЭРХ (7.1)
• Цалин хугацаандаа авах
• Аюулгүй ажлын байранд ажиллах
• Ээлжийн амралт эдлэх
• Гомдол, санал, хүсэлтээ чөлөөтэй гаргах
• НДШ-ийн тооцоогоо шалгах

▌ ЗАЙНААС АЖИЛЛАХ (6.4)
• Хэл хорио, онцгой нөхцөлд зайнаас ажиллах боломжтой
• Ажил олгогчийн зөвшөөрлөөр
"""

def extract_months(text):
    m = re.search(r'(\d+)\s*сар', text)
    return int(m.group(1)) if m else None

def extract_years(text):
    m = re.search(r'(\d+(?:\.\d+)?)\s*жил', text)
    if m: return float(m.group(1))
    months = extract_months(text)
    return months / 12 if months else None

def calc_leave_days(years):
    extra = 12 if years >= 20 else 9 if years >= 15 else 6 if years >= 10 else 3 if years >= 5 else 0
    return {"base": 15, "extra": extra, "total": 15 + extra}

def smart_answer(message):
    msg = message.lower()
    is_leave_q = any(k in msg for k in ["ээлжийн амралт", "амралт авч", "амралт авах", "амралт эдлэх"])
    if is_leave_q:
        months = extract_months(msg)
        years_val = extract_years(msg)
        if months and months < 6:
            return (f"📅 ЭЭЛЖИЙН АМРАЛТЫН ЭРХИЙН НӨХЦӨЛ:\n\n"
                    f"Та {months} сар ажилласан байна.\n\n"
                    f"❌ Одоохондоо ээлжийн амралт авах эрх үүсээгүй байна.\n\n"
                    f"Монгол Улсын Хөдөлмөрийн тухай хуулийн 79-р зүйлийн дагуу:\n"
                    f"• Ажилд ороод **6 сар болсны дараа** анх удаагаа авах эрхтэй.\n\n"
                    f"📌 {6 - months} сарын дараа (нийт 6 сар болоход) 15 өдрийн амралт авах эрхтэй болно.")
        if months and months >= 6:
            leave = calc_leave_days(months / 12)
            return (f"📅 ЭЭЛЖИЙН АМРАЛТ:\n\n"
                    f"Та {months} сар ({months/12:.1f} жил) ажилласан байна.\n\n"
                    f"✅ Амралт авах эрхтэй!\n\n"
                    f"• Үндсэн: {leave['base']} өдөр\n"
                    f"• Нэмэлт: +{leave['extra']} өдөр\n"
                    f"• Нийт: **{leave['total']} ажлын өдөр**\n\n"
                    f"HR-д хүсэлт гаргана уу.")
        if years_val is not None:
            leave = calc_leave_days(years_val)
            eligible = years_val >= 0.5
            status = "✅ Амралт авах эрхтэй!" if eligible else f"❌ Эрх үүсээгүй — {round(6 - years_val*12)} сарын дараа болно."
            return (f"📅 ЭЭЛЖИЙН АМРАЛТ:\n\n"
                    f"Та {years_val:.1f} жил ажилласан байна.\n{status}\n\n"
                    f"• Үндсэн: {leave['base']} өдөр\n"
                    f"• Нэмэлт: +{leave['extra']} өдөр\n"
                    f"• Нийт: **{leave['total']} ажлын өдөр**\n\n"
                    f"(79-р зүйл)")

    if any(k in msg for k in ["ндш", "нийгмийн даатгал", "татвар", "хааоат"]):
        sal_m = re.search(r'(\d[\d,\.]*)', msg)
        if sal_m:
            try:
                salary = float(sal_m.group(1).replace(",", ""))
                if salary < 10000: salary *= 10000
                ndsh = salary * 0.10
                tax = salary * (0.10 if salary <= 10_000_000 else 0.20)
                net = salary - ndsh - tax
                return (f"💰 ЦАЛИНГИЙН ТООЦООЛОЛ:\n\n"
                        f"Үндсэн цалин: {salary:,.0f} ₮\n"
                        f"НДШ (10%): -{ndsh:,.0f} ₮\n"
                        f"ХААОАТ ({10 if salary<=10_000_000 else 20}%): -{tax:,.0f} ₮\n\n"
                        f"Гарт авах: **{net:,.0f} ₮**\n\n"
                        f"Ажил олгогч нэмж {salary*0.115:,.0f} ₮ НДШ төлнө.")
            except: pass

    if any(k in msg for k in ["тараалт", "тараалтын мөнгө", "ажлаас гарвал"]):
        years_val = extract_years(msg)
        sal_m = re.search(r'(\d[\d,]*)\s*(?:төгрөг|₮)', msg)
        if years_val and sal_m:
            salary = float(sal_m.group(1).replace(",", ""))
            tara = salary * years_val
            return (f"💼 ТАРААЛТЫН МӨНГӨ:\n\n"
                    f"Ажилласан: {years_val:.1f} жил\n"
                    f"Дундаж цалин: {salary:,.0f} ₮\n"
                    f"Тараалт: **{tara:,.0f} ₮**\n\n"
                    f"Ажил олгогч санаачилсан тохиолдолд жил тутамд 1 сарын дундаж цалин олгоно.")
    return None

RULE_BASED_QA = [
    {"keywords": ["ээлжийн амралт", "амралт хэдэн", "амралтын өдөр", "жилийн амралт"],
     "answer": "📅 ЭЭЛЖИЙН АМРАЛТ (79-р зүйл):\n\n• Эрх үүсэх: 6 сарын дараа\n• 0-5 жил: 15 өдөр\n• 5-10 жил: 18 өдөр\n• 10-15 жил: 21 өдөр\n• 15-20 жил: 24 өдөр\n• 20+ жил: 27 өдөр\n\nХичнээн сар/жил ажилласанаа хэлвэл тооцоолж өгнө."},
    {"keywords": ["нийгмийн даатгал", "ндш", "татвар", "хааоат"],
     "answer": "🏦 НДШ БА ТАТВАР:\n\n• Ажилтан НДШ: 10%\n• Ажил олгогч НДШ: 11.5%\n• ХААОАТ: 10 саяас доош 10%, дээш 20%\n\nЦалингийнхаа дүнг хэлвэл гарт авах дүнг тооцоолж өгнө."},
    {"keywords": ["сахилгын", "шийтгэл", "зөрчил"],
     "answer": "⚠️ САХИЛГЫН ШИЙТГЭЛ (6.5):\n\n1️⃣ Хаалттай сануулах\n2️⃣ Нийтэд зарлах\n3️⃣ Цалин 20%-иар 3 сар бууруулах\n4️⃣ Албан тушаал бууруулах\n5️⃣ Ажлаас халах\n\n• Зөрчлөөс 6 сар, илрүүлснээс 1 сарын дотор шийтгэнэ\n• Нэг зөрчилд давхар шийтгэл ногдуулахгүй"},
    {"keywords": ["ажлаас гарах", "чөлөөлөгдөх", "тараалт"],
     "answer": "🚪 АЖЛААС ГАРАХ:\n\n• Өөрийн хүсэлтээр: 30 хоногийн өмнө HR-д бичгээр\n• Тараалт (ажил олгогч санаачилсан): жил тутамд 1 сарын дундаж цалин\n\nЖил, цалингийн дүнгээ хэлвэл тараалтыг тооцоолж өгнө."},
    {"keywords": ["чөлөо", "жирэмслэлт", "хүүхэд асрах"],
     "answer": "🏥 ЧӨЛӨОНИЙ ТӨРЛҮҮД:\n\n• Өвчний: эмчийн тодорхойлолтоор\n• Жирэмслэлт: 120 хоног цалинтай\n• Хүүхэд асрах: 3 жил хүртэл цалингүй\n• Гэрлэх: 3 хоног цалинтай\n• Гэр бүл нас барсан: 3 хоног цалинтай"},
    {"keywords": ["илүү цаг", "шөнийн ажил", "overtime"],
     "answer": "⏰ АЖЛЫН ЦАГИЙН НЭМЭГДЭЛ:\n\n• Илүү цаг: 1.5 дахин\n• Шөнийн ажил (22:00-06:00): +30%\n• Нийтийн амралт: 2 дахин\n• Сард 10ц, жилд 144ц хэтрэхгүй"},
    {"keywords": ["эрх", "ажилтны эрх", "гомдол"],
     "answer": "⚖️ АЖИЛТНЫ ЭРХ (7.1):\n\n• Цалин хугацаандаа авах\n• Аюулгүй ажлын байранд ажиллах\n• Ээлжийн амралт эдлэх\n• Гомдол, санал чөлөөтэй гаргах\n• НДШ тооцоогоо шалгах"},
    {"keywords": ["туршилт", "туршилтын хугацаа"],
     "answer": "📝 ТУРШИЛТЫН ХУГАЦАА:\n\n• Дээд тал: 3 сар (49-р зүйл)\n• Аль аль тал гэрээ цуцлах эрхтэй\n• Туршилтын үед бүрэн эрхийн нөхцөл олгоно"},
]

QUICK_QUESTIONS = [
    "Ээлжийн амралт хэдэн өдөр байдаг вэ?",
    "НДШ хэдэн хувь байдаг вэ?",
    "Ажлаас гарахдаа хэдэн хоногийн өмнө мэдэгдэх вэ?",
    "Сахилгын шийтгэлийн төрлүүд юу вэ?",
    "Жирэмслэлтийн чөлөо хэд вэ?",
    "Би 4 сар ажилласан, амралт авч болох уу?",
    "Цалин 2,000,000 бол НДШ хэд байх вэ?",
    "Туршилтын хугацаа хэдэн сар байдаг вэ?",
    "Тараалтын мөнгө хэрхэн тооцогддог вэ?",
    "Ажилтны эрхүүд юу вэ?",
]

async def get_ai_response(message, history, emp_name=""):
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if api_key and api_key.startswith("sk-ant"):
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=api_key)
            msgs = history[-10:] + [{"role": "user", "content": message}]
            response = client.messages.create(
                model="claude-sonnet-4-20250514", max_tokens=1000,
                system=f"""Та HR туслах AI chatbot юм. Ажилтнуудын хөдөлмөрийн эрх, үүрэг, журамтай холбоотой асуултад монгол хэлээр хариулна.

{COMPANY_KNOWLEDGE}

ДҮРЭМ:
1. Асуултын агуулгыг нарийн анализ хийж, тухайн хүний нөхцөлд тохирсон хариулт өг
2. Тоо, хугацаа агуулсан асуулт бол тооцоолж, тодорхой дүгнэлт хий
3. Хуулийн зүйл, заалтыг иш татна
4. Тодорхойгүй зүйлд "HR-д хандана уу" гэж зөвлөнө
5. Emoji ашиглана
6. Ажилтны нэр: {emp_name or 'ажилтан'}""",
                messages=msgs
            )
            return response.content[0].text
        except: pass
    smart = smart_answer(message)
    if smart: return smart
    msg_lower = message.lower()
    for qa in RULE_BASED_QA:
        if any(kw in msg_lower for kw in qa["keywords"]):
            return qa["answer"]
    return """🤖 Уучлаарай, хариулт олдсонгүй.\n\nДараах байдлаар асуувал нарийн хариулт өгнө:\n• "Би X сар/жил ажилласан, амралт авч болох уу?"\n• "Цалин X төгрөг бол НДШ хэд байх вэ?"\n• "X жил ажиллаад гарвал тараалт хэд вэ?"\n\nЭсвэл HR-ийн газарт хандана уу."""

@router.get("/chatbot", response_class=HTMLResponse)
async def chatbot_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    history = db.query(ChatMessage).filter(
        ChatMessage.user_id == user.id
    ).order_by(ChatMessage.created_at.desc()).limit(20).all()
    history.reverse()
    emp = None
    if user.employee_id:
        emp = db.query(Employee).filter(Employee.id == user.employee_id).first()
    has_api = bool(os.getenv("ANTHROPIC_API_KEY", "").startswith("sk-ant"))
    return templates.TemplateResponse("chatbot/chat.html", {
        "request": request, "user": user, "employee": emp,
        "history": history, "has_api": has_api,
        "quick_questions": QUICK_QUESTIONS,
    })

@router.post("/chatbot/send")
async def chatbot_send(request: Request, message: str = Form(...), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    recent = db.query(ChatMessage).filter(
        ChatMessage.user_id == user.id
    ).order_by(ChatMessage.created_at.desc()).limit(10).all()
    recent.reverse()
    history = []
    for m in recent:
        history.append({"role": "user", "content": m.message})
        if m.response:
            history.append({"role": "assistant", "content": m.response})
    emp_name = ""
    if user.employee_id:
        emp = db.query(Employee).filter(Employee.id == user.employee_id).first()
        if emp: emp_name = f"{emp.last_name} {emp.first_name}"
    response = await get_ai_response(message, history, emp_name)
    chat = ChatMessage(user_id=user.id, message=message, response=response,
                       created_at=datetime.utcnow())
    db.add(chat); db.commit()
    return JSONResponse({"response": response})

@router.post("/chatbot/clear")
async def chatbot_clear(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    db.query(ChatMessage).filter(ChatMessage.user_id == user.id).delete()
    db.commit()
    return RedirectResponse(url="/chatbot", status_code=302)
