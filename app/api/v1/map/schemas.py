from pydantic import BaseModel
from typing import Optional


class Coordinates(BaseModel):
    lat: float
    lng: float


class Company(BaseModel):
    id: str
    name: str
    name_ar: Optional[str] = None
    type: str  # state_company | private_company | multinational | public_hospital | research_center | industrial_zone | state_agency
    domains: list[str]
    relevant_majors: list[str]
    wilaya_code: int
    commune: Optional[str] = None
    address: Optional[str] = None
    coordinates: Coordinates
    description: str
    employee_count_range: Optional[str] = None
    website: Optional[str] = None
    internship_likelihood: str  # very_high | high | medium | low
    tags: list[str] = []
    # Enriched at query time:
    distance_km: Optional[float] = None
    source: str = "static"  # static | overpass


class CompanyListResponse(BaseModel):
    companies: list[Company]
    total: int
    filters_applied: dict
    center: Optional[Coordinates] = None
    radius_km: Optional[float] = None


class WilayaStats(BaseModel):
    wilaya_code: int
    wilaya_name_fr: str
    company_count: int
    domains_available: list[str]


class WilayaStatsResponse(BaseModel):
    wilayas: list[WilayaStats]
    total_companies: int
