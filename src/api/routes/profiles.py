from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.schemas import ProfileOut
from src.db.models import Profile
from src.db.session import get_db

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("", response_model=list[ProfileOut])
def list_profiles(db: Session = Depends(get_db)):
    return db.query(Profile).order_by(Profile.name).all()
