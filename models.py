from sqlalchemy import Column, Integer, String, DateTime, Date, ForeignKey, Text, Boolean, Float, Enum as SAEnum
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime
import enum

class UserRole(str, enum.Enum):
    HR_ADMIN = "HR_ADMIN"
    EMPLOYEE = "EMPLOYEE"

class ContractType(str, enum.Enum):
    FULL_TIME = "Үндсэн"
    PART_TIME = "Цагийн"
    CONTRACT = "Гэрээт"

class EmployeeStatus(str, enum.Enum):
    ACTIVE = "Ажиллаж байгаа"
    MATERNITY = "Хүүхэд асрах чөлөө"
    LONG_LEAVE = "Урт хугацааны чөлөо"
    CONTRACT = "Гэрээт ажилтан"
    RESIGNED = "Ажлаас гарсан"

class LeaveType(str, enum.Enum):
    ANNUAL = "Ээлжийн амралт"
    SICK = "Өвчний чөлөо"
    UNPAID = "Цалингүй чөлөо"
    MATERNITY = "Жирэмслэлтийн чөлөо"
    OTHER = "Бусад чөлөо"

class LeaveStatus(str, enum.Enum):
    PENDING = "Хүлээгдэж байна"
    APPROVED = "Зөвшөөрсөн"
    REJECTED = "Татгалзсан"

class RequestType(str, enum.Enum):
    ANNUAL_LEAVE = "Ээлжийн амралт"
    SALARY_CERT = "Цалингийн тодорхойлолт"
    JOB_DESC = "Ажлын байрны тодорхойлолт"
    BUSINESS_TRIP = "Томилолт"
    SICK_LEAVE = "Өвчний чөлөо"
    UNPAID_LEAVE = "Цалингүй чөлөо"
    OTHER = "Бусад"

class RequestStatus(str, enum.Enum):
    PENDING = "Хүлээгдэж байна"
    APPROVED = "Зөвшөөрсөн"
    REJECTED = "Татгалзсан"
    IN_PROGRESS = "Хянагдаж байна"

class DocumentType(str, enum.Enum):
    SALARY_CERT = "Цалингийн тодорхойлолт"
    JD = "Ажлын байрны тодорхойлолт"
    ORDER_HIRE = "Ажилд авах тушаал"
    ORDER_FIRE = "Ажлаас чөлөөлөх тушаал"
    ORDER_ANNUAL_LEAVE = "Ээлжийн амралт олгох тушаал"
    ORDER_LEAVE = "Чөлөо олгох тушаал"
    ORDER_DISCIPLINE = "Сахилгын арга хэмжээ авах тушаал"
    OTHER = "Бусад"

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    employees = relationship("Employee", back_populates="department")

class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True)
    last_name = Column(String(100), nullable=False)
    first_name = Column(String(100), nullable=False)
    register_number = Column(String(20), unique=True, nullable=True)
    phone = Column(String(20), default="")
    email = Column(String(200), default="")
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    position = Column(String(200), nullable=False)
    hire_date = Column(Date, nullable=True)
    base_salary = Column(Float, nullable=True)
    contract_type = Column(SAEnum(ContractType), default=ContractType.FULL_TIME)
    status = Column(SAEnum(EmployeeStatus), default=EmployeeStatus.ACTIVE)
    photo_path = Column(String(500), default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    department = relationship("Department", back_populates="employees")
    user = relationship("User", back_populates="employee", uselist=False)
    leave_requests = relationship("LeaveRequest", back_populates="employee")
    general_requests = relationship("GeneralRequest", back_populates="employee")
    generated_documents = relationship("GeneratedDocument", back_populates="employee")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    employee_code = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), nullable=False, default=UserRole.EMPLOYEE)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    employee = relationship("Employee", back_populates="user")
    chat_messages = relationship("ChatMessage", back_populates="user")

class GeneralRequest(Base):
    __tablename__ = "general_requests"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    request_type = Column(SAEnum(RequestType), nullable=False)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    status = Column(SAEnum(RequestStatus), default=RequestStatus.PENDING)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_note = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    employee = relationship("Employee", back_populates="general_requests")

class Policy(Base):
    __tablename__ = "policies"
    id = Column(Integer, primary_key=True)
    title = Column(String(300), nullable=False)
    category = Column(String(100), default="Ерөнхий")
    content = Column(Text, default="")
    file_path = Column(String(500), default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

class DocumentTemplate(Base):
    __tablename__ = "document_templates"
    id = Column(Integer, primary_key=True)
    name = Column(String(300), nullable=False)
    doc_type = Column(SAEnum(DocumentType), nullable=False)
    language = Column(String(10), default="mn")
    content = Column(Text, nullable=False)
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

class GeneratedDocument(Base):
    __tablename__ = "generated_documents"
    id = Column(Integer, primary_key=True)
    doc_type = Column(SAEnum(DocumentType), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    title = Column(String(500), nullable=False)
    doc_number = Column(String(100), default="")
    content = Column(Text, default="")
    file_path = Column(String(500), default="")
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    employee = relationship("Employee", back_populates="generated_documents")

class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type = Column(SAEnum(LeaveType), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    days = Column(Integer, nullable=False)
    reason = Column(Text, default="")
    status = Column(SAEnum(LeaveStatus), default=LeaveStatus.PENDING)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_note = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    employee = relationship("Employee", back_populates="leave_requests")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    response = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="chat_messages")
