from sqlalchemy import Column, Integer, String, DateTime, Enum,Text,ForeignKey,Float,Boolean
from sqlalchemy.orm import relationship
from pydantic import EmailStr
import enum
from datetime import datetime, timezone
import uuid
from database import Base
from sqlalchemy.sql import func
# Report categories
class Category(enum.Enum):
    Phone_Number = "Phone Number"
    Personnel_KOL = "Personnel/KOL"
    Company = "Company"
    Event = "Event"

# Report status
class Status(enum.Enum):
    Draft = "Draft"
    Publish = "Publish"
    Blacklist = "Blacklist"

# Vote type
class VoteType(enum.Enum):
    Blacklist = "Blacklist"
    Whitelist = "Whitelist"

# Proof type
class ProofType(enum.Enum):
    image = "image"
    video = "video"
    audio = "audio"

class Report(Base):
    __tablename__ = "reports"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    category = Column(Enum(Category), nullable=False)
    detail = Column(Text, nullable=True)
    proof_file = Column(String, nullable=True)
    proof_type = Column(Enum(ProofType), nullable=True)
    status = Column(Enum(Status), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # One-to-many relationship with Vote
    votes = relationship("Vote", back_populates="report", cascade="all, delete-orphan")

class Vote(Base):
    __tablename__ = "votes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False)
    report_id = Column(String(36), ForeignKey("reports.id"), nullable=False)
    vote_type = Column(Enum(VoteType), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Many-to-one relationship with Report
    report = relationship("Report", back_populates="votes")

#Donate Form
class ContributionInterest(enum.Enum):
    skills_time="Skills and time"
    project_data="Project/Data"
    infra ="Infrastructure"
    fin_commitment= "Financial Commitment"
    
class ContributionSkill(enum.Enum):
    ai_ml = "AI/ML"
    software = "Software (FE/BE)"
    design_ux = "Design/UX"
    product = "Product"
    data_bi = "Data/BI"
    security_legal = "Security/Legal"
    moderation = "Moderation"
    growth_content = "Growth/Content"

class ParticipationTime(enum.Enum):
    ad_hoc = "Ad-hoc / Mini Task"
    part_time = "Part-time"
    full_time = "Temporary full-time (per sprint)"

class Donate(Base):
    __tablename__ = "donates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False)
    phone_number = Column(String(100), nullable=False)
    organization = Column(String(100), nullable=True)
    contribution_interest = Column(
        Enum(ContributionInterest, name="contribution_interest_enum"), 
        nullable=False
    )
    
    contribution_skill = Column(
        Enum(ContributionSkill, name="contribution_skill_enum"),
        nullable=True  
    )
    
    participation_time = Column(
        Enum(ParticipationTime, name="participation_time_enum"),
        nullable=True  
    )
    
    referral_link = Column(String(255), nullable=True)  
    note = Column(Text, nullable=True)  
    accept_information = Column(Boolean, nullable=False, default=False)
    accept_no_abuse = Column(Boolean, nullable=False, default=False)
    captcha_code = Column(String(6), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
