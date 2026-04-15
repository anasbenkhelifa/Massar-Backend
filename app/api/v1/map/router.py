from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.api.deps import get_current_user
from app.models.user import User
from app.services import map_service
from app.api.v1.map.schemas import (
    Company, CompanyListResponse, Coordinates,
    WilayaStats, WilayaStatsResponse,
)
from app.core.exceptions import NotFound

router = APIRouter(prefix="/map", tags=["Map"])

VALID_DOMAINS = {
    "technology", "engineering", "medicine", "law",
    "business", "architecture", "science", "agriculture", "arts",
}


def _parse_domains(domains: Optional[str]) -> Optional[list[str]]:
    if not domains:
        return None
    return [d.strip() for d in domains.split(",") if d.strip() in VALID_DOMAINS]


# ── Public endpoints ─────────────────────────────────────────────────────────

@router.get("/companies", response_model=CompanyListResponse)
async def list_companies(
    domains: Optional[str] = Query(None, description="Comma-separated: technology,medicine,engineering"),
    wilaya: Optional[int] = Query(None, description="Wilaya code (1-58)"),
    lat: Optional[float] = Query(None, description="Center latitude for radius search"),
    lng: Optional[float] = Query(None, description="Center longitude for radius search"),
    radius_km: float = Query(50.0, ge=5, le=300, description="Search radius in km"),
    live: bool = Query(False, description="Also query OpenStreetMap (slower but more results)"),
):
    """
    Returns companies/organizations where students in the given fields could intern.

    - Pass `domains` to filter by field (recommended)
    - Pass `wilaya` to filter by Algerian province
    - Pass `lat`+`lng`+`radius_km` for radius-based search
    - Set `live=true` to include real-time OpenStreetMap results (adds ~2s)
    """
    parsed_domains = _parse_domains(domains)

    companies, filters = await map_service.get_companies(
        domains=parsed_domains,
        wilaya_code=wilaya,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
        include_live=live,
    )

    center = None
    if lat is not None and lng is not None:
        center = Coordinates(lat=lat, lng=lng)
    elif wilaya and wilaya in map_service.WILAYA_CENTERS:
        c = map_service.WILAYA_CENTERS[wilaya]
        center = Coordinates(lat=c[0], lng=c[1])

    return CompanyListResponse(
        companies=[Company(**c) for c in companies],
        total=len(companies),
        filters_applied=filters,
        center=center,
        radius_km=radius_km,
    )


@router.get("/companies/{company_id}", response_model=Company)
async def get_company(company_id: str):
    """Get full details for a single company (called when user taps a map pin)."""
    company = map_service.get_company_by_id(company_id)
    if not company:
        raise NotFound(detail="Company not found")
    return Company(**company)


@router.get("/wilayas/stats", response_model=WilayaStatsResponse)
async def wilaya_stats(
    domains: Optional[str] = Query(None, description="Comma-separated domain filter"),
):
    """
    Returns company count per wilaya — used for the overview/heatmap
    before the user zooms into a specific province.
    """
    parsed_domains = _parse_domains(domains)
    stats = map_service.get_wilaya_stats(parsed_domains)

    return WilayaStatsResponse(
        wilayas=[WilayaStats(**s) for s in stats],
        total_companies=sum(s["company_count"] for s in stats),
    )


# ── Auth-required: personalized for the logged-in student ────────────────────

@router.get("/profile-companies", response_model=CompanyListResponse)
async def profile_companies(
    radius_km: float = Query(60.0, ge=5, le=300),
    live: bool = Query(False),
    user: User = Depends(get_current_user),
):
    """
    (Auth required) — same as /companies but automatically reads the logged-in
    student's profile (domains + home location) so the app doesn't need to
    pass any query params.

    Perfect for the Map tab: open the tab → call this endpoint → render pins.
    """
    from sqlalchemy import select
    from app.db.session import AsyncSessionLocal
    from app.models.onboarding_session import OnboardingSession

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(OnboardingSession)
            .where(OnboardingSession.user_id == user.id)
            .order_by(OnboardingSession.created_at.desc())
        )
        session = result.scalar_one_or_none()

    # Fallback if no session yet
    domains = None
    wilaya = None
    lat = None
    lng = None

    if session:
        interests = session.step_3_data or {}
        personal = session.step_1_data or {}
        location = session.step_4_data or {}

        domains = interests.get("domains") or None
        wilaya = personal.get("wilaya_code") or location.get("home_wilaya") or None

    companies, filters = await map_service.get_companies(
        domains=domains,
        wilaya_code=wilaya,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
        include_live=live,
    )

    center = None
    if wilaya and wilaya in map_service.WILAYA_CENTERS:
        c = map_service.WILAYA_CENTERS[wilaya]
        center = Coordinates(lat=c[0], lng=c[1])

    filters["auto_resolved_from_profile"] = True

    return CompanyListResponse(
        companies=[Company(**c) for c in companies],
        total=len(companies),
        filters_applied=filters,
        center=center,
        radius_km=radius_km,
    )
