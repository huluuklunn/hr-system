# 📺 HR Удирдлагын Систем — Бүрэн хувилбар

Телевизийн компаниудад зориулсан HR системийн MVP хувилбар.

---

## ⚡ ХУРДАН ЭХЛЭХ (5 минут)

### 1-р алхам: Python шалгах
```bash
python3 --version
# Python 3.10-3.13 байх ёстой (3.14 ажилладаг)
```

### 2-р алхам: Хавтасt нээх
```bash
cd hr_system   # татаж задалсан хавтасруу орно
```

### 3-р алхам: Virtual environment үүсгэх
```bash
python3 -m venv venv
source venv/bin/activate     # Mac/Linux
# venv\Scripts\activate       # Windows
```

### 4-р алхам: Санг суулгах
```bash
pip install -r requirements.txt
```

### 5-р алхам: .env файл үүсгэх
```bash
cp .env.example .env
```
`.env` файлыг нээгээд `COMPANY_NAME`-г өөрчилнө үү.

### 6-р алхам: Анхны өгөгдөл суулгах
```bash
python3 seed.py
python3 seed_templates.py
```

### 7-р алхам: Сервер асаах
```bash
uvicorn main:app --reload --port 8000
```

### 8-р алхам: Браузерт нээх
**http://localhost:8000**

---

## 🔑 НЭВТРЭХ ЭРХҮҮД

| Эрх | Ажилтны код | Нууц үг |
|-----|------------|---------|
| HR Админ | `HR001` | `hr1234` |
| Нягтлан | `ACC001` | `acc1234` |
| Ажилтан | `EMP001` | `emp1234` |

---

## 🤖 AI CHATBOT ИДЭВХЖҮҮЛЭХ

1. [console.anthropic.com](https://console.anthropic.com) → API Keys → Create key
2. `.env` файлд оруулна:
```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```
3. Сервер дахин асаана → Chatbot AI горим болно 🟢

---

## ✅ ФУНКЦУУДЫН ЖАГСААЛТ

**Хэрэглэгчийн эрх:**
- ✅ Role-based нэвтрэлт (HR Админ / Ажилтан / Нягтлан)
- ✅ Ажилтны код + нууц үгээр нэвтрэх

**Ажилтны бүртгэл:**
- ✅ Ажилтан нэмэх, засах, харах
- ✅ Хэлтсийн бүтэц
- ✅ Хайлт, шүүлт

**Баримт бичиг:**
- ✅ Цалингийн тодорхойлолт (Монгол/Англи)
- ✅ Ажлын байрны тодорхойлолт (JD Draft)
- ✅ 9 төрлийн тушаалын загвар
- ✅ Байгууллагын загвар оруулах систем
- ✅ Word (.docx) татах
- ✅ Архив

**Ээлжийн амралт:**
- ✅ Хүсэлт илгээх (ажилтан)
- ✅ Зөвшөөрөх / Татгалзах (HR Админ)
- ✅ Амралтын тооцоолуур (хуулийн 79-р зүйл)

**HR Chatbot:**
- ✅ Суурь горим — Шунхлай ХХК-ийн журам + Хөдөлмөрийн хуульд суурилсан
- ✅ Ухаалаг тооцоолол (сар, жилийг ойлгож хариулна)
- ✅ AI горим — Claude API key нэмэхэд автоматаар асна

---

## 📁 ФАЙЛЫН БҮТЭЦ

```
hr_system/
├── main.py              ← FastAPI апп
├── models.py            ← Өгөгдлийн загварууд
├── database.py          ← DB холболт
├── auth.py              ← Нэвтрэлт
├── seed.py              ← Анхны өгөгдөл
├── seed_templates.py    ← Компанийн загварууд
├── requirements.txt
├── .env.example
├── routers/
│   ├── auth.py
│   ├── dashboard.py
│   ├── employees.py
│   ├── documents.py
│   ├── leave.py
│   └── chatbot.py       ← AI + rule-based chatbot
├── templates/           ← HTML загварууд
│   ├── base.html
│   ├── login.html
│   ├── dashboard/
│   ├── employees/
│   ├── documents/
│   ├── leave/
│   └── chatbot/
└── uploads/             ← Word/PDF файлууд
```

---

## ⚠️ НИЙТЛЭГ АЛДАА

**"uvicorn not found":**
```bash
pip install uvicorn
# эсвэл:
python3 -m uvicorn main:app --reload --port 8000
```

**SQLAlchemy алдаа (Python 3.14):**
```bash
pip install --upgrade sqlalchemy
```

**Port 8000 ашиглагдаж байвал:**
```bash
lsof -ti:8000 | xargs kill -9
# эсвэл өөр port:
uvicorn main:app --reload --port 8001
```

---

## 🌐 CLOUD DEPLOY (Render.com)

1. GitHub-д код оруулна
2. [render.com](https://render.com) → New Web Service
3. Build: `pip install -r requirements.txt && python seed.py && python seed_templates.py`
4. Start: `uvicorn main:app --host 0.0.0.0 --port 10000`
5. Environment variables оруулна (.env-ийн утгуудыг)
