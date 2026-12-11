from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.auth.security import get_current_user
from app.database.models import User
from app.probes.monitor import TARGETS, SiteState, delete_site_from_db, save_site_to_db

router = APIRouter(prefix="/api/sites", tags=["sites"])


class SiteCreate(BaseModel):
    url: str
    name: str
    method: str = "GET"
    expected_keyword: str = ""


@router.get("/", response_model=list[dict])
async def list_sites():
    return [
        {
            "url": s.url,
            "name": s.name,
            "status": s.status,
            "response_time_ms": s.response_time_ms,
            "consecutive_failures": s.consecutive_failures,
            "error": s.error,
            "last_checked_at": s.last_checked_at,
            "diagnosis": s.diagnosis,
            "owner_email": s.owner_email,
            "owner_username": s.owner_username,
        }
        for s in TARGETS
    ]


@router.post("/", status_code=201)
async def add_site(
    site: SiteCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    if any(s.url == site.url for s in TARGETS):
        raise HTTPException(status_code=400, detail="Site déjà surveillé")

    if not save_site_to_db(
        site.url, site.name, current_user.email, current_user.username
    ):
        raise HTTPException(status_code=500, detail="Erreur sauvegarde BDD")

    TARGETS.append(
        SiteState(
            url=site.url,
            name=site.name,
            owner_email=current_user.email,
            owner_username=current_user.username,
            method=site.method,
            expected_keyword=site.expected_keyword,
        )
    )
    return {"message": "Site ajouté avec succès"}


@router.delete("/", status_code=200)
async def delete_site(url: str = Query(...)):
    for i, site in enumerate(TARGETS):
        if site.url == url:
            TARGETS.pop(i)
            delete_site_from_db(url)
            return {"message": "Site supprimé"}
    raise HTTPException(status_code=404, detail="Site non trouvé")
