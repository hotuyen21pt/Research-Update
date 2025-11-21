from pydantic import BaseModel, EmailStr, UUID4
from enum import Enum
from typing import Optional
from datetime import datetime, timezone
from models import (
    Category, Status, VoteType, ProofType,
    ContributionInterest, ContributionSkill, ParticipationTime
)
class ReportCreate(BaseModel):
    title: str
    description: str
    category_str: str
    detail: Optional[str] = None
    status_str: str

class ReportUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category_str: Optional[str] = None
    detail: Optional[str] = None
    status_str: Optional[str] = None

class ReportRead(BaseModel):
    id: UUID4
    title: str
    description: str
    category: Category
    detail: Optional[str]
    status: Status
    proof_file: Optional[str]
    proof_type: Optional[ProofType]
    created_at: datetime
    updated_at: datetime|None=None

    class Config:
        from_attributes = True

class VoteCreate(BaseModel):
    user_id: str
    report_id: str
    vote_type: VoteType

class VoteRead(VoteCreate):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class DonateCreate(BaseModel):
    name: str
    email: EmailStr
    phone_number: str
    organization: Optional[str] = None

    contribution_interest: ContributionInterest
    contribution_skill: Optional[ContributionSkill] = None
    participation_time: Optional[ParticipationTime] = None

    referral_link: Optional[str] = None
    note: Optional[str] = None

    accept_information: bool
    accept_no_abuse: bool

    captcha_input: str      
    captcha_code: str       

class DonateRead(BaseModel):
    id: int

    name: str
    email: EmailStr
    phone_number: str
    organization: Optional[str] = None

    contribution_interest: ContributionInterest
    contribution_skill: Optional[ContributionSkill] = None
    participation_time: Optional[ParticipationTime] = None

    referral_link: Optional[str] = None
    note: Optional[str] = None

    accept_information: bool
    accept_no_abuse: bool
    captcha_code: str

    created_at: datetime

    class Config:
        orm_mode = True

