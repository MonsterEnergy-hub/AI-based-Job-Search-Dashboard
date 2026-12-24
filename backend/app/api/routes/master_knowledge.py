import io
import json
import zipfile
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.master_knowledge import CommitteeMember, MasterKnowledgeItem, MasterRule
from app.models.profile import CareerProfile
from app.services.master_knowledge import build_master_context, ensure_defaults
from app.services.privacy import redact_personal_data, require_reviewed_redacted_text

router = APIRouter(prefix="/master-knowledge", tags=["Master-Wissen und KI-Gremium"])
MAX_DOCUMENT_BYTES = 15 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class KnowledgeInput(BaseModel):
    title: str = Field(min_length=1, max_length=250)
    source_type: str = Field(default="manual", max_length=40)
    content: str = Field(min_length=1, max_length=200_000)
    private_values: dict[str, list[str]] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list, max_length=30)


class ReviewInput(BaseModel):
    confirmed_by_user: bool


class ToggleInput(BaseModel):
    active: bool


class CommitteeInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    perspective: str = Field(min_length=1, max_length=300)
    instructions: str = Field(min_length=1, max_length=10_000)
    enabled: bool = True
    sort_order: int = 0


class RuleInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    instructions: str = Field(min_length=1, max_length=20_000)
    enabled: bool = True


def _known_private_values(db: Session, supplied: dict[str, list[str]]) -> dict[str, list[str]]:
    values = {key: [value for value in items if isinstance(value, str) and value.strip()] for key, items in supplied.items()}
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile:
        if profile.full_name:
            values.setdefault("name", []).append(profile.full_name)
    return {key: list(dict.fromkeys(items)) for key, items in values.items()}


def _item_read(item: MasterKnowledgeItem) -> dict:
    return {
        "id": item.id, "title": item.title, "source_type": item.source_type,
        "original_filename": item.original_filename, "original_content": item.original_content,
        "ai_safe_content": item.ai_safe_content, "findings": item.findings or [],
        "tags": item.tags or [], "reviewed_for_ai": item.reviewed_for_ai,
        "active": item.active, "created_at": item.created_at, "updated_at": item.updated_at,
    }


def _create_item(db: Session, *, title: str, source_type: str, content: str,
                 private_values: dict[str, list[str]] | None = None, tags: list[str] | None = None,
                 original_filename: str | None = None, file_bytes: bytes | None = None) -> MasterKnowledgeItem:
    if len(content) > 200_000:
        raise HTTPException(status_code=413, detail="Der extrahierte Text darf maximal 200.000 Zeichen umfassen.")
    if source_type not in {"employment_reference", "cv", "certificate", "project", "ikigai", "manual"}:
        raise HTTPException(status_code=422, detail="Unbekannte Art der Wissensquelle.")
    known = _known_private_values(db, private_values or {})
    scan = redact_personal_data(content, personal_values=known)
    item_id = str(uuid4())
    file_path = None
    if file_bytes is not None and original_filename:
        suffix = Path(original_filename).suffix.lower()
        folder = settings.documents_dir / "master-knowledge"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{item_id}{suffix}"
        target.write_bytes(file_bytes)
        file_path = str(target)
    item = MasterKnowledgeItem(
        id=item_id, title=title.strip(), source_type=source_type,
        original_filename=Path(original_filename).name if original_filename else None,
        file_path=file_path, original_content=content, ai_safe_content=scan["redacted_text"],
        private_values=known, findings=scan["findings"], tags=tags or [],
        reviewed_for_ai=False, active=True,
    )
    db.add(item)
    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        if file_path:
            Path(file_path).unlink(missing_ok=True)
        raise
    return item


def _extract_document(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        return content.decode("utf-8-sig")
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content), strict=True)
        if len(reader.pages) > 100:
            raise ValueError("PDF enthält mehr als 100 Seiten.")
        extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
        if len(extracted) > 200_000:
            raise ValueError("Extrahierter Text überschreitet 200.000 Zeichen.")
        return extracted
    if suffix == ".docx":
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            if len(package.infolist()) > 1_000 or sum(part.file_size for part in package.infolist()) > 50 * 1024 * 1024:
                raise ValueError("DOCX-Inhalt überschreitet die erlaubte Grösse.")
            if any(part.filename.startswith("/") or ".." in Path(part.filename).parts for part in package.infolist()):
                raise ValueError("DOCX enthält ungültige interne Pfade.")
        from docx import Document
        document = Document(io.BytesIO(content))
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        extracted = "\n".join(parts)
        if len(extracted) > 200_000:
            raise ValueError("Extrahierter Text überschreitet 200.000 Zeichen.")
        return extracted
    raise HTTPException(status_code=415, detail="Unterstützt werden PDF-, DOCX- und TXT-Dateien.")


@router.get("")
def list_master_knowledge(db: Session = Depends(get_db)):
    ensure_defaults(db)
    items = db.scalars(select(MasterKnowledgeItem).order_by(MasterKnowledgeItem.created_at.desc())).all()
    committee = db.scalars(select(CommitteeMember).order_by(CommitteeMember.sort_order)).all()
    rules = db.scalars(select(MasterRule).order_by(MasterRule.rule_key)).all()
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    return {
        "profile_reviewed_for_ai": bool(profile and profile.ai_reviewed_for_context),
        "items": [_item_read(item) for item in items],
        "committee": [{"role_key": m.role_key, "name": m.name, "perspective": m.perspective, "instructions": m.instructions, "enabled": m.enabled, "sort_order": m.sort_order} for m in committee],
        "rules": [{"rule_key": r.rule_key, "title": r.title, "instructions": r.instructions, "enabled": r.enabled} for r in rules],
    }


@router.post("/profile/review")
def review_career_profile_for_ai(payload: ReviewInput, db: Session = Depends(get_db)):
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile is None:
        raise HTTPException(status_code=404, detail="Bitte zuerst das Karriereprofil erstellen.")
    if not payload.confirmed_by_user:
        raise HTTPException(status_code=400, detail="Bitte bestätige die manuelle Prüfung des Karriereprofils.")
    known = _known_private_values(db, {})
    profile_content = {
        "professional_summary": profile.professional_summary,
        "work_history": profile.work_history,
        "education": profile.education,
        "skills": profile.skills,
        "languages": profile.languages,
        "interests": profile.interests,
        "values": profile.values,
        "preferences": profile.preferences,
        "ikigai": profile.ikigai,
        "likert_assessments": profile.likert_assessments,
    }
    serialized = json.dumps(profile_content, ensure_ascii=False)
    safe = redact_personal_data(serialized, personal_values=known)["redacted_text"]
    try:
        require_reviewed_redacted_text(safe, confirmed_by_user=True, personal_values=known)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    profile.ai_reviewed_for_context = True
    db.commit()
    return {"success": True, "profile_reviewed_for_ai": True}

@router.post("/items", status_code=201)
def add_knowledge_text(payload: KnowledgeInput, db: Session = Depends(get_db)):
    item = _create_item(db, title=payload.title, source_type=payload.source_type, content=payload.content,
                        private_values=payload.private_values, tags=payload.tags)
    return _item_read(item)


@router.post("/items/upload", status_code=201)
async def upload_knowledge_document(
    title: str = Form(..., min_length=1, max_length=250),
    source_type: str = Form(default="employment_reference", max_length=40),
    private_values: str = Form(default="{}"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unterstützt werden PDF-, DOCX- und TXT-Dateien.")
    content = await file.read(MAX_DOCUMENT_BYTES + 1)
    await file.close()
    if len(content) > MAX_DOCUMENT_BYTES:
        raise HTTPException(status_code=413, detail="Dokumente dürfen maximal 15 MB gross sein.")
    try:
        supplied = json.loads(private_values)
        if not isinstance(supplied, dict) or any(not isinstance(v, list) for v in supplied.values()):
            raise ValueError
        extracted = _extract_document(filename, content)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Dokument oder lokale Datenschutzangaben konnten nicht gelesen werden.") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Text konnte aus dem Dokument nicht extrahiert werden. Bei gescannten PDFs bitte zuerst OCR lokal ausführen.") from exc
    if not extracted.strip():
        raise HTTPException(status_code=422, detail="Das Dokument enthält keinen auslesbaren Text. Für Bild-PDFs ist eine lokale OCR-Erkennung nötig.")
    item = _create_item(db, title=title, source_type=source_type, content=extracted,
                        private_values=supplied, original_filename=filename, file_bytes=content)
    return _item_read(item)


@router.post("/items/{item_id}/review")
def review_knowledge_item(item_id: str, payload: ReviewInput, db: Session = Depends(get_db)):
    item = db.get(MasterKnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Wissenseintrag nicht gefunden.")
    if not payload.confirmed_by_user:
        raise HTTPException(status_code=400, detail="Bitte bestätige die manuelle Datenschutzprüfung.")
    try:
        require_reviewed_redacted_text(item.ai_safe_content, confirmed_by_user=True, personal_values=item.private_values)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    item.reviewed_for_ai = True
    db.commit()
    db.refresh(item)
    return _item_read(item)


@router.patch("/items/{item_id}/active")
def set_knowledge_active(item_id: str, payload: ToggleInput, db: Session = Depends(get_db)):
    item = db.get(MasterKnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Wissenseintrag nicht gefunden.")
    item.active = payload.active
    db.commit()
    return {"id": item.id, "active": item.active}


@router.delete("/items/{item_id}")
def delete_knowledge_item(item_id: str, db: Session = Depends(get_db)):
    item = db.get(MasterKnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Wissenseintrag nicht gefunden.")
    if item.file_path:
        Path(item.file_path).unlink(missing_ok=True)
    db.delete(item)
    db.commit()
    return {"success": True}


@router.put("/committee/{role_key}")
def update_committee_member(role_key: str, payload: CommitteeInput, db: Session = Depends(get_db)):
    ensure_defaults(db)
    member = db.scalar(select(CommitteeMember).where(CommitteeMember.role_key == role_key))
    if member is None:
        raise HTTPException(status_code=404, detail="Gremiumsrolle nicht gefunden.")
    for key, value in payload.model_dump().items():
        setattr(member, key, value)
    db.commit()
    return {"role_key": member.role_key, "name": member.name, "perspective": member.perspective, "instructions": member.instructions, "enabled": member.enabled, "sort_order": member.sort_order}


@router.post("/rules", status_code=201)
def add_master_rule(payload: RuleInput, db: Session = Depends(get_db)):
    ensure_defaults(db)
    rule = MasterRule(rule_key=f"custom_{uuid4().hex}", **payload.model_dump())
    db.add(rule)
    db.commit()
    return {"rule_key": rule.rule_key, "title": rule.title, "instructions": rule.instructions, "enabled": rule.enabled}


@router.put("/rules/{rule_key}")
def update_master_rule(rule_key: str, payload: RuleInput, db: Session = Depends(get_db)):
    ensure_defaults(db)
    rule = db.scalar(select(MasterRule).where(MasterRule.rule_key == rule_key))
    if rule is None:
        raise HTTPException(status_code=404, detail="Master-Regel nicht gefunden.")
    for key, value in payload.model_dump().items():
        setattr(rule, key, value)
    db.commit()
    return {"rule_key": rule.rule_key, "title": rule.title, "instructions": rule.instructions, "enabled": rule.enabled}


@router.get("/context-preview")
def preview_master_context(db: Session = Depends(get_db)):
    ensure_defaults(db)
    return build_master_context(db)
