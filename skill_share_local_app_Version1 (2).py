"""
Skill Share Local App - Core Prototype

This prototype uses FastAPI for backend services,
and can be connected to a frontend web/mobile UI.
Use, adapt, and extend as needed.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, validator
from typing import List, Optional
from geopy.distance import geodesic

app = FastAPI(title="Skill Share Local App")

### --- User Models ---

class UserProfile(BaseModel):
    id: int
    full_name: str
    address: str
    phone: str
    email: EmailStr
    password: str  # (in real app, store hashed)
    profile_picture_url: Optional[str]
    bio: Optional[str] = ""
    is_teacher: bool = False
    background: Optional[str] = ""
    qualifications: Optional[str] = ""
    latitude: float
    longitude: float
    skills_offered: List[str] = []
    availability: List[str] = []  # e.g. ["Monday", "Wednesday", "Saturday"]
    teaching_modes: List[str] = []  # ["in_person", "zoom", "facetime", "text"]
    reviews: List[str] = []

    @validator('teaching_modes', pre=True, always=True)
    def validate_modes(cls, v):
        valid = {"in_person", "zoom", "facetime", "text"}
        assert set(v).issubset(valid)
        return v

# In-memory 'database' for users
USERS_DB = []

### --- Skill Listing ---

class SkillListing(BaseModel):
    skill_name: str
    teachers: List[int] = []  # user IDs

SKILL_LISTINGS = []

# Helper: find users within X km
def get_users_within_radius(curr_lat, curr_lon, radius_km=10):
    results = []
    for u in USERS_DB:
        if geodesic((curr_lat, curr_lon), (u.latitude, u.longitude)).km <= radius_km:
            results.append(u)
    return results


### --- API Endpoints ---

@app.post("/signup", response_model=UserProfile)
def signup(user: UserProfile):
    existing = next((u for u in USERS_DB if u.email == user.email), None)
    if existing:
        raise HTTPException(status_code=400, detail="User already exists")
    user.id = len(USERS_DB) + 1
    USERS_DB.append(user)
    return user

@app.post("/become_teacher/{user_id}")
def become_teacher(user_id: int, skills: List[str], background: str, qualifications: str, availability: List[str], teaching_modes: List[str]):
    user = next((u for u in USERS_DB if u.id == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_teacher = True
    user.skills_offered = skills
    user.background = background
    user.qualifications = qualifications
    user.availability = availability
    user.teaching_modes = teaching_modes
    # Add to available skill listings
    for skill in skills:
        s = next((sl for sl in SKILL_LISTINGS if sl.skill_name == skill), None)
        if not s:
            SKILL_LISTINGS.append(SkillListing(skill_name=skill, teachers=[user.id]))
        else:
            if user.id not in s.teachers:
                s.teachers.append(user.id)
    return {"ok": True}

@app.get("/find_teachers")
def find_teachers(skill: str, latitude: float, longitude: float):
    # Find skill, then teachers within 10km
    s = next((sl for sl in SKILL_LISTINGS if sl.skill_name.lower() == skill.lower()), None)
    if not s:
        return []
    teacher_users = []
    for tid in s.teachers:
        teacher = next((u for u in USERS_DB if u.id == tid), None)
        if teacher and geodesic((latitude, longitude), (teacher.latitude, teacher.longitude)).km <= 10:
            teacher_users.append(teacher)
    return teacher_users

@app.post("/leave_review/{teacher_id}")
def leave_review(teacher_id: int, review: str):
    teacher = next((u for u in USERS_DB if u.id == teacher_id and u.is_teacher), None)
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")
    teacher.reviews.append(review)
    return {"ok": True}

@app.get("/teachers_skills/{skill}")
def teachers_by_skill(skill: str):
    s = next((sl for sl in SKILL_LISTINGS if sl.skill_name.lower() == skill.lower()), None)
    if not s:
        return []
    teachers = [u for u in USERS_DB if u.id in s.teachers]
    return teachers

@app.get("/me/{user_id}", response_model=UserProfile)
def my_profile(user_id: int):
    u = next((u for u in USERS_DB if u.id == user_id), None)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    return u

### --- Moderation, Reporting and Verification Endpoints (stub) ---

@app.post("/report_user/{user_id}")
def report_user(user_id: int, reason: str):
    # TODO: Mark user as reported, alert admins, etc.
    return {"reported": True, "user_id": user_id, "reason": reason}

@app.post("/verify_identity/{user_id}")
def verify_identity(user_id: int, doc_url: str):
    # Simulate verification
    return {"verified": True, "user_id": user_id}

@app.post("/schedule_session/{teacher_id}")
def schedule_session(teacher_id: int, student_id: int, date: str, mode: str):
    # Can add validation for matching dates, allowed modes, etc.
    return {"teacher_id": teacher_id, "student_id": student_id, "date": date, "mode": mode, "status": "scheduled"}


# --- Notes ---
# - This is a backend prototype. For production, add authentication (JWT, OAuth), proper password hashing, and a real database.
# - UI layout (tabs: Skills | Teach | Profile | Hobbies) can be built in React Native, Flutter, or Streamlit for demo.
# - Main logic: user discovery (10km), flexible skills, hobbies, review system, reporting, safety features.
# - Frontend will display colored rectangles for categories, blue/white as main colors, rounded corners.
# - Extend as needed for real deployment, e.g., push notifications, chat, video-call integration APIs, etc.

# ------- END -------