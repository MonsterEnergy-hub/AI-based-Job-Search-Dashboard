from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.profile import CareerProfile, ProfileVersion
from app.schemas.profile import CareerProfileInput, CareerProfileRead

router = APIRouter(prefix="/profile", tags=["Karriereprofil"])


def _snapshot(profile: CareerProfile) -> dict:
    return {
        "full_name": profile.full_name,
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
        "ai_reviewed_for_context": profile.ai_reviewed_for_context,
        "version": profile.version,
    }


@router.get("", response_model=CareerProfileRead | None)
def get_profile(db: Session = Depends(get_db)):
    return db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))


@router.put("", response_model=CareerProfileRead)
def save_profile(payload: CareerProfileInput, db: Session = Depends(get_db)):
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    values = payload.model_dump(exclude={"change_note"})

    if profile is None:
        profile = CareerProfile(**values)
        db.add(profile)
        db.flush()
        profile.version = 1
    else:
        # Preserve newer structured data when older clients omit these fields.
        for key in ("ikigai", "likert_assessments"):
            if key not in payload.model_fields_set:
                values.pop(key, None)
        changed = any(getattr(profile, key) != value for key, value in values.items())
        if changed:
            profile.version += 1
            profile.ai_reviewed_for_context = False
            for key, value in values.items():
                setattr(profile, key, value)
        else:
            return profile

    db.add(ProfileVersion(
        profile_id=profile.id,
        version=profile.version,
        snapshot=_snapshot(profile),
        change_note=payload.change_note,
    ))
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/versions")
def list_profile_versions(db: Session = Depends(get_db)):
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile is None:
        return []
    versions = db.scalars(
        select(ProfileVersion).where(ProfileVersion.profile_id == profile.id).order_by(ProfileVersion.version.desc())
    ).all()
    return [
        {"version": item.version, "change_note": item.change_note, "created_at": item.created_at, "snapshot": item.snapshot}
        for item in versions
    ]


@router.get("/{profile_id}", response_model=CareerProfileRead)
def get_profile_by_id(profile_id: str, db: Session = Depends(get_db)):
    profile = db.get(CareerProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Karriereprofil nicht gefunden.")
    return profile
