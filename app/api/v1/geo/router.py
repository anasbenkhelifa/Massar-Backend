import json
import os
from pathlib import Path
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.core.exceptions import WilayaNotFound

router = APIRouter(prefix="/geo", tags=["Geography"])

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data"


def _load_json(filename: str) -> list | dict:
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/wilayas")
async def get_wilayas():
    """
    Return all 58 Algerian wilayas with code, name (ar + fr), and region.
    Cacheable — changes never.
    """
    return _load_json("wilayas.json")


@router.get("/communes")
async def get_communes(wilaya: int = Query(..., ge=1, le=58, description="Wilaya code (1–58)")):
    """
    Return all communes for a given wilaya code.
    Used to populate cascading commune dropdown after wilaya selection.
    """
    data = _load_json("communes.json")
    if isinstance(data, dict):
        communes = data.get(str(wilaya), [])
    else:
        communes = [c for c in data if c.get("wilaya_code") == wilaya]

    if not communes:
        # Check if wilaya itself is valid
        wilayas = _load_json("wilayas.json")
        valid_codes = [w["code"] for w in wilayas]
        if wilaya not in valid_codes:
            raise WilayaNotFound()

    return communes


@router.get("/universities")
async def get_universities(
    wilaya: int | None = Query(None, ge=1, le=58, description="Filter by wilaya code"),
    type: str | None = Query(None, description="Filter by type: university | ecole | institute | grande_ecole"),
):
    """
    Return universities, optionally filtered by wilaya and/or type.
    """
    data = _load_json("universities.json")
    results = data if isinstance(data, list) else []

    if wilaya is not None:
        results = [u for u in results if u.get("wilaya_code") == wilaya]
    if type and type != "any":
        results = [u for u in results if u.get("type") == type]

    return results
