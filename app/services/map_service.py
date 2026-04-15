"""
Map service — combines curated static company data with live Overpass API results.

Static data  → fast, always available, curated for Algeria
Overpass API → live OSM data for nearby businesses/industrial zones (free, no key)
"""
import json
import math
import httpx
from pathlib import Path
from functools import lru_cache
from typing import Optional

DATA_DIR = Path(__file__).parent.parent.parent / "data"

DOMAIN_TO_OSM = {
    "technology": [
        '["office"~"it|company"]',
        '["amenity"="internet_cafe"]',
    ],
    "engineering": [
        '["industrial"~"factory|warehouse"]',
        '["landuse"="industrial"]',
        '["building"="industrial"]',
    ],
    "medicine": [
        '["amenity"~"hospital|clinic|pharmacy|doctors"]',
        '["healthcare"]',
    ],
    "law": [
        '["office"~"lawyer|legal|notary"]',
    ],
    "business": [
        '["office"~"company|financial|accountant|insurance"]',
        '["amenity"="bank"]',
    ],
    "architecture": [
        '["office"~"architect|urban_planner"]',
    ],
    "science": [
        '["amenity"~"research_institute|laboratory"]',
        '["building"="laboratory"]',
    ],
    "agriculture": [
        '["landuse"~"farm|farmyard|greenhouse"]',
        '["office"="agricultural"]',
    ],
}

WILAYA_NAMES = {
    1: "Adrar", 2: "Chlef", 3: "Laghouat", 4: "Oum El Bouaghi", 5: "Batna",
    6: "Béjaïa", 7: "Biskra", 8: "Béchar", 9: "Blida", 10: "Bouira",
    11: "Tamanrasset", 12: "Tébessa", 13: "Tlemcen", 14: "Tiaret", 15: "Tizi Ouzou",
    16: "Alger", 17: "Djelfa", 18: "Jijel", 19: "Sétif", 20: "Saïda",
    21: "Skikda", 22: "Sidi Bel Abbès", 23: "Annaba", 24: "Guelma", 25: "Constantine",
    26: "Médéa", 27: "Mostaganem", 28: "M'Sila", 29: "Mascara", 30: "Ouargla",
    31: "Oran", 32: "El Bayadh", 33: "Illizi", 34: "Bordj Bou Arréridj", 35: "Boumerdès",
    36: "El Tarf", 37: "Tindouf", 38: "Tissemsilt", 39: "El Oued", 40: "Khenchela",
    41: "Souk Ahras", 42: "Tipaza", 43: "Mila", 44: "Aïn Defla", 45: "Naâma",
    46: "Aïn Témouchent", 47: "Ghardaïa", 48: "Relizane", 49: "Timimoun",
    50: "Bordj Badji Mokhtar", 51: "Ouled Djellal", 52: "Béni Abbès", 53: "In Salah",
    54: "In Guezzam", 55: "Touggourt", 56: "Djanet", 57: "El M'Ghair", 58: "El Meniaa",
}

# Rough wilaya center coordinates (lat, lng)
WILAYA_CENTERS = {
    16: (36.7367, 3.0869),
    31: (35.6969, -0.6331),
    25: (36.3650, 6.6147),
    19: (36.1898, 5.4108),
    15: (36.7117, 4.0449),
    5:  (35.5665, 6.1745),
    23: (36.9000, 7.7667),
    6:  (36.7509, 5.0564),
    41: (36.2842, 7.9517),
    21: (36.8762, 6.9067),
    34: (36.0646, 4.7528),
    35: (36.7600, 3.4800),
    9:  (36.4688, 2.8288),
    30: (31.9539, 5.3248),
}


@lru_cache(maxsize=1)
def _load_companies() -> list[dict]:
    path = DATA_DIR / "companies.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _filter_static(
    domains: Optional[list[str]],
    wilaya_code: Optional[int],
    center_lat: Optional[float],
    center_lng: Optional[float],
    radius_km: float,
) -> list[dict]:
    companies = _load_companies()
    results = []

    for c in companies:
        # Domain filter
        if domains:
            if not any(d in c.get("domains", []) for d in domains):
                continue

        company_lat = c["coordinates"]["lat"]
        company_lng = c["coordinates"]["lng"]

        # Location filter — prefer radius if center provided, fallback to wilaya
        if center_lat is not None and center_lng is not None:
            dist = _haversine_km(center_lat, center_lng, company_lat, company_lng)
            if dist > radius_km:
                continue
            c = dict(c)
            c["distance_km"] = round(dist, 1)
        elif wilaya_code is not None:
            if c.get("wilaya_code") != wilaya_code:
                continue
        # If neither provided, return all (unfiltered by location)

        results.append(c)

    # Sort by distance if available, else by internship_likelihood
    likelihood_order = {"very_high": 0, "high": 1, "medium": 2, "low": 3}
    results.sort(key=lambda x: (
        x.get("distance_km", 9999),
        likelihood_order.get(x.get("internship_likelihood", "low"), 3),
    ))

    return results


async def _fetch_overpass(
    lat: float,
    lng: float,
    radius_m: int,
    domains: list[str],
) -> list[dict]:
    """Fetch nearby businesses/facilities from OpenStreetMap via Overpass API."""
    # Build union of OSM filters for given domains
    node_filters = []
    for domain in domains:
        for tag_filter in DOMAIN_TO_OSM.get(domain, []):
            node_filters.append(f'node{tag_filter}(around:{radius_m},{lat},{lng});')
            node_filters.append(f'way{tag_filter}(around:{radius_m},{lat},{lng});')

    if not node_filters:
        return []

    query = f"""
[out:json][timeout:20];
(
  {''.join(node_filters)}
);
out center 50;
"""
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                "https://overpass-api.de/api/interpreter",
                data={"data": query},
            )
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        return []

    results = []
    for element in data.get("elements", []):
        tags = element.get("tags", {})
        name = tags.get("name") or tags.get("name:fr") or tags.get("name:ar")
        if not name:
            continue

        # Get coordinates (way elements have a center)
        if element["type"] == "way":
            center = element.get("center", {})
            e_lat = center.get("lat")
            e_lng = center.get("lon")
        else:
            e_lat = element.get("lat")
            e_lng = element.get("lon")

        if not e_lat or not e_lng:
            continue

        dist = _haversine_km(lat, lng, e_lat, e_lng)

        results.append({
            "id": f"osm_{element['id']}",
            "name": name,
            "name_ar": tags.get("name:ar"),
            "type": tags.get("office") or tags.get("amenity") or tags.get("industrial") or "company",
            "domains": domains,
            "relevant_majors": [],
            "wilaya_code": None,
            "commune": tags.get("addr:city") or tags.get("addr:suburb"),
            "address": tags.get("addr:full") or tags.get("addr:street"),
            "coordinates": {"lat": e_lat, "lng": e_lng},
            "description": f"Business found via OpenStreetMap. Type: {tags.get('office') or tags.get('amenity') or 'company'}.",
            "employee_count_range": None,
            "website": tags.get("website"),
            "internship_likelihood": "medium",
            "tags": [],
            "distance_km": round(dist, 1),
            "source": "overpass",
        })

    return results


def _deduplicate(static: list[dict], live: list[dict]) -> list[dict]:
    """Remove Overpass entries that are too close to a static entry (likely duplicates)."""
    seen_coords = [(c["coordinates"]["lat"], c["coordinates"]["lng"]) for c in static]
    filtered_live = []
    for lc in live:
        lc_lat = lc["coordinates"]["lat"]
        lc_lng = lc["coordinates"]["lng"]
        is_dup = any(
            _haversine_km(lc_lat, lc_lng, slat, slng) < 0.3  # within 300m
            for slat, slng in seen_coords
        )
        if not is_dup:
            filtered_live.append(lc)
    return static + filtered_live


async def get_companies(
    domains: Optional[list[str]] = None,
    wilaya_code: Optional[int] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius_km: float = 50.0,
    include_live: bool = False,
) -> tuple[list[dict], dict]:
    """
    Main query function — returns (companies, filter_summary).
    Set include_live=True to also query Overpass API.
    """
    # If lat/lng not provided but wilaya given, use wilaya center
    center_lat = lat
    center_lng = lng
    if center_lat is None and wilaya_code and wilaya_code in WILAYA_CENTERS:
        center_lat, center_lng = WILAYA_CENTERS[wilaya_code]

    static = _filter_static(domains, wilaya_code, center_lat, center_lng, radius_km)

    live = []
    if include_live and center_lat is not None and center_lng is not None:
        live = await _fetch_overpass(
            center_lat, center_lng,
            int(radius_km * 1000),
            domains or [],
        )

    companies = _deduplicate(static, live) if include_live else static

    filters = {
        "domains": domains or [],
        "wilaya_code": wilaya_code,
        "radius_km": radius_km,
        "include_live_data": include_live,
        "static_count": len(static),
        "live_count": len(live),
    }

    return companies, filters


def get_wilaya_stats(domains: Optional[list[str]] = None) -> list[dict]:
    """Return count of matching companies per wilaya."""
    companies = _load_companies()
    stats: dict[int, set[str]] = {}

    for c in companies:
        if domains and not any(d in c.get("domains", []) for d in domains):
            continue
        w = c.get("wilaya_code")
        if w:
            if w not in stats:
                stats[w] = set()
            stats[w].update(c.get("domains", []))

    return [
        {
            "wilaya_code": w,
            "wilaya_name_fr": WILAYA_NAMES.get(w, f"Wilaya {w}"),
            "company_count": sum(
                1 for c in companies
                if c.get("wilaya_code") == w
                   and (not domains or any(d in c.get("domains", []) for d in domains))
            ),
            "domains_available": list(domains_set),
        }
        for w, domains_set in sorted(stats.items())
    ]


def get_company_by_id(company_id: str) -> Optional[dict]:
    """Return a single company by its ID."""
    for c in _load_companies():
        if c["id"] == company_id:
            return c
    return None
