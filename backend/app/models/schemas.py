from pydantic import BaseModel, Field
from typing import Optional, List, Any
import datetime

# --- AUTH & USER SCHEMAS ---
class UserLogin(BaseModel):
    email: str
    password: str

class UserRegister(BaseModel):
    email: str
    password: str = Field(min_length=6)
    full_name: str
    role: str = Field(pattern="^(SENIOR|FAMILY|CAREGIVER|DOCTOR|ADMIN)$")
    phone: Optional[str] = None
    preferred_language: Optional[str] = "en"
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None

class DemoSwitchRequest(BaseModel):
    user_id: str

class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None

# --- MEDICATION SCHEMAS ---
class MedicationCreate(BaseModel):
    name: str
    dosage: str
    form: Optional[str] = "TABLET"
    instructions: Optional[str] = None
    instructions_hi: Optional[str] = None
    time_slots: List[str] = ["MORNING"] # MORNING, AFTERNOON, EVENING, NIGHT
    scheduled_times: List[str] = ["08:00"]
    total_stock: int = 30
    low_stock_threshold: int = 5
    prescribed_by: Optional[str] = None
    start_date: str # YYYY-MM-DD
    end_date: Optional[str] = None
    color_code: Optional[str] = "#2563EB"

class MedicationUpdate(BaseModel):
    name: Optional[str] = None
    dosage: Optional[str] = None
    instructions: Optional[str] = None
    instructions_hi: Optional[str] = None
    total_stock: Optional[int] = None
    low_stock_threshold: Optional[int] = None
    is_active: Optional[bool] = None

class DoseActionRequest(BaseModel):
    dose_log_id: str
    action: str = Field(pattern="^(TAKEN|SKIPPED)$")
    skip_reason: Optional[str] = None
    notes: Optional[str] = None

class StockRefillRequest(BaseModel):
    medication_id: str
    added_quantity: int = Field(gt=0)

# --- VITALS SCHEMAS ---
class VitalsCreate(BaseModel):
    senior_id: Optional[str] = None
    systolic: Optional[float] = Field(None, ge=50, le=260)
    diastolic: Optional[float] = Field(None, ge=30, le=160)
    blood_sugar: Optional[float] = Field(None, ge=30, le=600)
    sugar_context: Optional[str] = "FASTING"
    heart_rate: Optional[int] = Field(None, ge=30, le=220)
    spo2: Optional[float] = Field(None, ge=50, le=100)
    temperature: Optional[float] = Field(None, ge=90, le=110)
    weight: Optional[float] = Field(None, ge=20, le=250)
    notes: Optional[str] = None

# --- FAMILY LINK SCHEMAS ---
class FamilyInviteCreate(BaseModel):
    relative_email: str
    relationship_type: str # e.g. DAUGHTER, SON, SPOUSE, CAREGIVER
    can_view_vitals: bool = True
    can_manage_meds: bool = True
    can_receive_emergency_alerts: bool = True
    location_sharing_consent: bool = False

class FamilyAcceptInvite(BaseModel):
    invite_code: str

class FamilyConsentUpdate(BaseModel):
    link_id: str
    can_view_vitals: Optional[bool] = None
    can_manage_meds: Optional[bool] = None
    can_receive_emergency_alerts: Optional[bool] = None
    location_sharing_consent: Optional[bool] = None
    status: Optional[str] = None # ACCEPTED or REVOKED

# --- APPOINTMENTS SCHEMAS ---
class AppointmentCreate(BaseModel):
    senior_id: Optional[str] = None
    doctor_name: str
    specialty: str
    appointment_time: str # YYYY-MM-DD HH:MM
    clinic_address: Optional[str] = None
    symptoms_notes: Optional[str] = None

class AppointmentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(CONFIRMED|COMPLETED|CANCELLED)$")
    doctor_notes: Optional[str] = None

# --- EMERGENCY SOS SCHEMAS ---
class EmergencyTriggerRequest(BaseModel):
    senior_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    share_location: bool = False

class EmergencyResolveRequest(BaseModel):
    alert_id: str
    resolution_notes: str

# --- AI ASSISTANT SCHEMAS ---
class AIChatRequest(BaseModel):
    message: str
    language: Optional[str] = "en" # 'en' or 'hi'
    senior_id: Optional[str] = None

class PrescriptionOCRRequest(BaseModel):
    extracted_text: str
    senior_id: Optional[str] = None
