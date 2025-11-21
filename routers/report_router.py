from fastapi import APIRouter, Depends, HTTPException, Form, File, UploadFile, Query
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select
from datetime import datetime, timezone
from typing import List,Optional
import uuid, os

from database import get_db
from models import Report, Vote, ProofType, Status, VoteType, Category
from schemas import ReportRead, VoteCreate, VoteRead

router = APIRouter(prefix="/reports", tags=["Report"])
UPLOAD_DIR = "uploads"

# Ensure the upload directory exists
MAX_FILE_SIZE = 20 * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/jpg", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/mpeg", "video/quicktime"}
ALLOWED_AUDIO_TYPES = {"audio/mpeg", "audio/wav", "audio/x-wav", "audio/mp3"}
ALLOWED_EXTS = {"jpg", "jpeg", "png", "webp", "mp4", "mov", "mp3", "wav"}


def validate_uploaded_file(upload: UploadFile):
    if not upload or not upload.filename:
        return
    ext = upload.filename.split(".")[-1].lower()
    mime = upload.content_type.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file extension '.{ext}'. Allowed: {', '.join(ALLOWED_EXTS)}"
        )
    if (
        mime not in ALLOWED_IMAGE_TYPES
        and mime not in ALLOWED_VIDEO_TYPES
        and mime not in ALLOWED_AUDIO_TYPES
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {mime}"
        )
    file_bytes = upload.file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large: {len(file_bytes)/1024/1024:.2f} MB. Max allowed: {MAX_FILE_SIZE/1024/1024} MB."
        )
    upload.file.seek(0)


# ----- Create report -----
@router.post("/", response_model=ReportRead)
def create_report(
    title: str = Form(...),
    description: str = Form(...),
    category: Category = Form(...),
    detail: str = Form(None),
    status: Status = Form(...),
    proof_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    file_path: Optional[str] = None
    proof_type: Optional[ProofType] = None

    if proof_file is not None and proof_file.filename:
        validate_uploaded_file(proof_file)
        ext = proof_file.filename.split(".")[-1].lower()
        file_name = f"{uuid.uuid4()}.{ext}"
        file_path = os.path.join(UPLOAD_DIR, file_name)
        with open(file_path, "wb") as f:
            f.write(proof_file.file.read())
        proof_file.file.seek(0)

        content_type = proof_file.content_type.split('/')[0]
        if content_type == "image":
            proof_type = ProofType.image
        elif content_type == "video":
            proof_type = ProofType.video
        elif content_type == "audio":
            proof_type = ProofType.audio

    report = Report(
        title=title,
        description=description,
        category=category,
        detail=detail,
        status=status,
        proof_file=file_path,
        proof_type=proof_type
    )

    db.add(report)
    db.commit()
    db.refresh(report)
    return report

# ----- Patch report -----
@router.patch("/{report_id}", response_model=ReportRead)
def patch_report(
    report_id: str,
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    category: Optional[Category] = Form(None),
    detail: Optional[str] = Form(None),
    status: Optional[Status] = Form(None),
    proof_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    # Lấy report từ DB
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Cập nhật các trường nếu được truyền
    if title is not None:
        report.title = title
    if description is not None:
        report.description = description
    if category is not None:
        report.category = category
    if detail is not None:
        report.detail = detail
    if status is not None:
        report.status = status

    # Xử lý file proof nếu có upload mới
    if proof_file is not None and proof_file.filename:
        validate_uploaded_file(proof_file)
        ext = proof_file.filename.split(".")[-1].lower()
        file_name = f"{uuid.uuid4()}.{ext}"
        file_path = os.path.join(UPLOAD_DIR, file_name)
        with open(file_path, "wb") as f:
            f.write(proof_file.file.read())
        proof_file.file.seek(0)

        content_type = proof_file.content_type.split('/')[0]
        if content_type == "image":
            report.proof_type = ProofType.image
        elif content_type == "video":
            report.proof_type = ProofType.video
        elif content_type == "audio":
            report.proof_type = ProofType.audio

        # Xóa file cũ nếu có
        if report.proof_file and os.path.exists(report.proof_file):
            os.remove(report.proof_file)
        report.proof_file = file_path

    db.commit()
    db.refresh(report)
    return report

# ----- List published reports -----
class ReportWithVotes(ReportRead):
    whitelist_votes: int = 0
    blacklist_votes: int = 0


@router.get("/publish/", response_model=List[ReportWithVotes])
def list_publish_reports(
    db: Session = Depends(get_db),
    limit: int = Query(20),
    offset: int = Query(0)
):
    stmt = select(Report).options(selectinload(Report.votes)) \
                         .where(Report.status == Status.Publish) \
                         .limit(limit).offset(offset)
    result = db.execute(stmt)
    reports = result.scalars().all()

    now = datetime.now(timezone.utc)
    reports_to_update = []
    reports_with_votes = []

    for r in reports:
        bl = sum(1 for v in r.votes if v.vote_type == VoteType.Blacklist)
        wl = sum(1 for v in r.votes if v.vote_type == VoteType.Whitelist)

        if (now - r.created_at).days >= 30 and bl > wl:
            r.status = Status.Blacklist
            reports_to_update.append(r)
        else:
            reports_with_votes.append(
                ReportWithVotes(
                    id=r.id,
                    title=r.title,
                    description=r.description,
                    category=r.category,
                    detail=r.detail,
                    status=r.status,
                    proof_file=r.proof_file,
                    proof_type=r.proof_type,
                    created_at=r.created_at,
                    updated_at=r.updated_at,
                    whitelist_votes=wl,
                    blacklist_votes=bl
                )
            )

    if reports_to_update:
        for r in reports_to_update:
            db.add(r)
        db.commit()

    return reports_with_votes

# ----- Delete report -----
@router.delete("/{report_id}", response_model=dict)
def delete_report(report_id: str, db: Session = Depends(get_db)):
    # Lấy report từ DB
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Xóa file proof nếu có
    if report.proof_file and os.path.exists(report.proof_file):
        os.remove(report.proof_file)
    
    # Xóa report
    db.delete(report)
    db.commit()
    
    return {"detail": f"Report {report_id} deleted successfully"}

# ----- Get report by ID -----
@router.get("/{report_id}", response_model=ReportRead)
def get_report(report_id: str, db: Session = Depends(get_db)):
    stmt = select(Report).options(selectinload(Report.votes)).where(Report.id == report_id)
    result = db.execute(stmt)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(404, "Report not found")
    return report


# ----- Vote on report -----
@router.post("/votes/", response_model=VoteRead)
def vote_report(vote_in: VoteCreate, db: Session = Depends(get_db)):
    report = db.get(Report, vote_in.report_id)
    if not report:
        raise HTTPException(404, "Report not found")

    if report.status != Status.Publish:
        raise HTTPException(403, f"Report must be in '{Status.Publish.value}' status to be voted on.")

    stmt = select(Vote).where(Vote.user_id == vote_in.user_id, Vote.report_id == vote_in.report_id)
    existing_vote = db.execute(stmt).scalar_one_or_none()

    if existing_vote:
        existing_vote.vote_type = vote_in.vote_type
        existing_vote.created_at = datetime.utcnow()
        db.commit()
        db.refresh(existing_vote)
        return existing_vote

    vote = Vote(
        user_id=vote_in.user_id,
        report_id=vote_in.report_id,
        vote_type=vote_in.vote_type
    )
    db.add(vote)
    db.commit()
    db.refresh(vote)
    return vote
