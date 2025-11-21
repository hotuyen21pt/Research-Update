from fastapi import APIRouter, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List
from datetime import datetime
from pydantic import BaseModel,EmailStr, ValidationError
from database import get_db
from models import Donate
from schemas import DonateCreate, DonateRead,ContributionInterest,ContributionSkill,ParticipationTime
import random, string

def generate_captcha(length=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))


router = APIRouter(prefix="/donates", tags=["Donate"])

@router.get("/captcha/", response_model=str)
def get_captcha():
    return generate_captcha()

# ----- Create donation -----
class EmailValidator(BaseModel):
    email: EmailStr
    
@router.post("/", response_model=DonateRead)
def create_donate(
    name: str = Form(...),
    email: str = Form(...),
    phone_number: str = Form(...),
    organization: str = Form(None),

    contribution_interest: ContributionInterest = Form(...),
    contribution_skill: ContributionSkill = Form(...),
    participation_time: ParticipationTime = Form(...),

    referral_link: str = Form(None),
    note: str = Form(None),

    accept_information: bool = Form(...),
    accept_no_abuse: bool = Form(...),

    captcha_code: str = Form(...),
    captcha_input: str = Form(...),

    db: Session = Depends(get_db)
):
    """Creates a new donation record with captcha validation."""
    if captcha_input != captcha_code:
        raise HTTPException(status_code=400, detail="Captcha code is incorrect.")
    
    try:
        validated = EmailValidator(email=email)
        valid_email = validated.email
    except ValidationError:
        raise HTTPException(status_code=400, detail="Invalid Email")
    
    donate = Donate(
        name=name,
        email=str(valid_email),
        phone_number=phone_number,
        organization=organization,

        contribution_interest=contribution_interest,
        contribution_skill=contribution_skill,
        participation_time=participation_time,

        referral_link=referral_link,
        note=note,

        accept_information=accept_information,
        accept_no_abuse=accept_no_abuse,

        captcha_code=captcha_code,
        created_at=datetime.utcnow()
    )

    db.add(donate)
    db.commit()
    db.refresh(donate)
    return donate

# List donations
@router.get("/", response_model=List[DonateRead])
def list_donations(
    db: Session = Depends(get_db),
    limit: int = 20,
    offset: int = 0
):
    stmt = select(Donate).limit(limit).offset(offset)
    return db.scalars(stmt).all()
