"""
Travel time service using OpenRouteService (ORS) API.
Calculates commute time from student's home to each university
for each transport mode they selected.

API docs: https://openrouteservice.org/dev/#/api-docs/v2/directions
Free tier: 2,000 requests/day — enough for typical usage.
"""
import json
import httpx
from pathlib import Path

from app.core.config import settings

ORS_BASE = "https://api.openrouteservice.org/v2/directions"
DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"

# ORS profile mapping (transport_mode → ORS routing profile)
ORS_PROFILES = {
    "car": "driving-car",
    "motorcycle": "driving-car",  # closest available
    "bus": "driving-car",         # simulate bus with car time × 1.4
    "walk": "foot-walking",
    "train": "driving-car",       # approximate
    "taxi": "driving-car",
}

# Bus/train time multipliers (ORS doesn't have public transit for Algeria)
TIME_MULTIPLIERS = {
    "car": 1.0,
    "motorcycle": 0.9,
    "bus": 1.5,       # bus stops + waiting time
    "train": 1.2,
    "taxi": 1.1,
    "walk": 1.0,
}


def _load_universities() -> list[dict]:
    path = DATA_DIR / "universities.json"
    if not path.exists():
        return []
    with open(path) as f:
        return json.load(f)


async def _geocode_commune(commune_name: str, wilaya_code: int) -> tuple[float, float] | None:
    """
    Geocode a commune using Nominatim (OSM).
    Returns (lat, lng) or None if not found.
    """
    query = f"{commune_name}, wilaya {wilaya_code}, Algeria"
    url = "https://nominatim.openstreetmap.org/search"
    headers = {"User-Agent": "MassarPlus/1.0 (massar.dz)"}
    params = {"q": query, "format": "json", "limit": 1, "countrycodes": "dz"}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            results = resp.json()
            if results:
                return float(results[0]["lat"]), float(results[0]["lon"])
    except Exception:
        pass
    return None


async def _get_travel_time_ors(
    origin_lat: float,
    origin_lng: float,
    dest_lat: float,
    dest_lng: float,
    profile: str,
) -> int | None:
    """
    Get travel time in minutes via OpenRouteService.
    Returns None if API fails or key is not set.
    """
    if not settings.ORS_API_KEY:
        return None

    url = f"{ORS_BASE}/{profile}"
    headers = {
        "Authorization": settings.ORS_API_KEY,
        "Content-Type": "application/json",
    }
    body = {
        "coordinates": [[origin_lng, origin_lat], [dest_lng, dest_lat]],
        "units": "m",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            duration_seconds = data["routes"][0]["summary"]["duration"]
            return int(duration_seconds / 60)
    except Exception:
        return None


def _estimate_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Haversine distance in km — used as fallback when ORS is unavailable."""
    import math
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c


def _fallback_travel_time(distance_km: float, mode: str) -> int:
    """Rough estimate in minutes when ORS is unavailable."""
    speeds_kmh = {
        "car": 50, "motorcycle": 55, "taxi": 45,
        "bus": 30, "train": 60, "walk": 5,
    }
    speed = speeds_kmh.get(mode, 40)
    return max(5, int((distance_km / speed) * 60))


async def calculate_travel_times(profile: dict) -> dict:
    """
    Main entry point — calculate travel times from home to all universities
    for each transport mode the student selected.
    """
    personal = profile.get("personal", {})
    location = profile.get("location", {})

    commune_name = personal.get("commune_name") or location.get("home_commune", "")
    wilaya_code = personal.get("wilaya_code") or location.get("home_wilaya", 16)
    transport_modes = location.get("transport_modes", ["car"])
    max_commute = location.get("max_commute_min", 60)
    willing_to_relocate = location.get("willing_to_relocate", "no")
    prefers_housing = location.get("prefers_housing", False)
    preferred_uni_type = location.get("preferred_uni_type", "any")

    # Geocode home location
    home_coords = await _geocode_commune(commune_name, wilaya_code)
    if not home_coords:
        return {
            "universities": [],
            "error": f"Could not geocode '{commune_name}', wilaya {wilaya_code}",
            "home_wilaya": wilaya_code,
        }

    home_lat, home_lng = home_coords

    # Load candidate universities
    all_unis = _load_universities()

    # Filter by type preference
    if preferred_uni_type and preferred_uni_type != "any":
        candidate_unis = [u for u in all_unis if u.get("type") == preferred_uni_type]
    else:
        candidate_unis = all_unis

    # Filter by relocation willingness
    if willing_to_relocate == "no":
        candidate_unis = [u for u in candidate_unis if u.get("wilaya_code") == wilaya_code]
    elif willing_to_relocate == "same_wilaya":
        candidate_unis = [u for u in candidate_unis if u.get("wilaya_code") == wilaya_code]
    elif willing_to_relocate == "nearby_wilaya":
        # Include same wilaya + neighbors (simplified: within ~150km)
        candidate_unis = [
            u for u in candidate_unis
            if _estimate_distance_km(
                home_lat, home_lng,
                u["coordinates"]["lat"], u["coordinates"]["lng"]
            ) <= 150
        ]
    # "anywhere" → keep all

    results = []
    for uni in candidate_unis:
        uni_lat = uni["coordinates"]["lat"]
        uni_lng = uni["coordinates"]["lng"]
        distance_km = _estimate_distance_km(home_lat, home_lng, uni_lat, uni_lng)

        commute_by_mode: dict[str, int | None] = {}

        for mode in transport_modes:
            ors_profile = ORS_PROFILES.get(mode)
            minutes = None

            if ors_profile and settings.ORS_API_KEY:
                raw_minutes = await _get_travel_time_ors(
                    home_lat, home_lng, uni_lat, uni_lng, ors_profile
                )
                if raw_minutes is not None:
                    minutes = int(raw_minutes * TIME_MULTIPLIERS.get(mode, 1.0))

            if minutes is None:
                # Fallback estimation
                minutes = _fallback_travel_time(distance_km, mode)

            commute_by_mode[mode] = minutes

        # Use fastest commute for filtering
        fastest = min(commute_by_mode.values())
        within_limit = fastest <= max_commute

        results.append({
            "id": uni.get("id"),
            "name": uni.get("name"),
            "name_short": uni.get("name_short"),
            "type": uni.get("type"),
            "wilaya_code": uni.get("wilaya_code"),
            "commune": uni.get("commune"),
            "coordinates": uni.get("coordinates"),
            "distance_km": round(distance_km, 1),
            "commute_by_mode": commute_by_mode,
            "fastest_commute_min": fastest,
            "within_limit": within_limit,
            "has_housing": uni.get("has_housing", False),
            "available_majors": uni.get("available_majors", []),
            "language_of_instruction": uni.get("language_of_instruction", []),
        })

    # Sort by fastest commute
    results.sort(key=lambda x: x["fastest_commute_min"])

    within_limit = [r for r in results if r["within_limit"]]
    beyond_limit = [r for r in results if not r["within_limit"]]

    return {
        "home_coords": {"lat": home_lat, "lng": home_lng},
        "home_commune": commune_name,
        "home_wilaya": wilaya_code,
        "universities_within_limit": within_limit,
        "universities_beyond_limit": beyond_limit,
        "max_commute_min": max_commute,
        "ors_available": bool(settings.ORS_API_KEY),
        "total_searched": len(candidate_unis),
    }
