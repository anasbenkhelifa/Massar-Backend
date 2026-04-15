"""
AI Pipeline Modules — full implementations using Gemini 2.0 Flash.
Each module receives the full profile snapshot and returns a structured dict.
"""
import json
import re
from typing import Any
from google import genai
from google.genai import types as genai_types

from app.core.config import settings

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def _extract_json(text: str) -> Any:
    """Extract JSON from LLM response, handling markdown code fences."""
    # Remove ```json ... ``` fences
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text)
    text = text.strip()
    return json.loads(text)


async def _gemini(prompt: str) -> str:
    client = _get_client()
    response = await client.aio.models.generate_content(
        model="gemini-2.0-flash",
        contents=prompt,
        config=genai_types.GenerateContentConfig(
            temperature=0.4,
            max_output_tokens=4096,
        ),
    )
    return response.text


# ── Module 1: Major Suggestion ─────────────────────────────────────────────────

async def run_major_suggestion(job_id: str, profile: dict) -> dict:
    """Generate top 3 major recommendations ranked by fit score."""
    p = profile.get("personal", {})
    a = profile.get("academic", {})
    i = profile.get("interests", {})
    loc = profile.get("location", {})

    prompt = f"""You are an Algerian university academic counselor with deep knowledge of
the Algerian higher education system (universities, écoles, instituts).

Analyze this student's profile and recommend the top 3 university majors most suitable for them.
Return ONLY a valid JSON array — no explanation outside the JSON.

Student Profile:
- Name: {p.get('full_name', 'Unknown')}
- Birth year: {p.get('birth_year', 'Unknown')} (age ~{2026 - p.get('birth_year', 2006)})
- Wilaya: {p.get('wilaya_code', 'Unknown')}
- Bac stream: {a.get('bac_stream', 'Unknown')}
- Bac year: {a.get('bac_year', 'Unknown')}
- Bac average: {a.get('bac_average', 'Unknown')}/20
- Bac mention: {a.get('bac_mention', 'Unknown')}
- Strong subjects: {', '.join(a.get('strong_subjects', []) or ['not specified'])}
- Weak subjects: {', '.join(a.get('weak_subjects', []) or ['none'])}
- Currently enrolled: {a.get('currently_enrolled', False)}
- Current major (if enrolled): {a.get('current_major', 'N/A')}
- Extracurriculars: {', '.join(a.get('extracurriculars', []) or ['none'])}
- Interest domains: {', '.join(i.get('domains', []) or ['not specified'])}
- Liked activities: {', '.join(i.get('liked_activities', []) or ['not specified'])}
- Work style: {', '.join(i.get('work_style', []) or ['not specified'])}
- Environment preference: {i.get('environment_pref', 'not specified')}
- Short-term goal: {i.get('short_term_goal', 'not specified')}
- Sector preference: {i.get('sector_preference', 'not specified')}
- Salary priority: {i.get('salary_priority', 'not specified')}
- Preferred uni type: {loc.get('preferred_uni_type', 'any')}
- Preferred language of study: {loc.get('preferred_language_of_study', 'french')}
- Willing to relocate: {loc.get('willing_to_relocate', 'no')}
- Extra context: {i.get('extra_context', 'none')}

Return this exact JSON structure (no extra text):
[
  {{
    "rank": 1,
    "major_name_fr": "Génie Logiciel",
    "major_name_ar": "هندسة البرمجيات",
    "field": "technology",
    "fit_score": 0.92,
    "reasoning": "Detailed 2-3 sentence explanation in {loc.get('preferred_language_of_study', 'french')} of why this major fits this student specifically",
    "suggested_universities": ["ESI", "USTHB", "ENP"],
    "career_paths": ["Software Engineer", "Data Scientist", "CTO"],
    "required_bac_minimum": 13.0,
    "study_duration_years": 5,
    "job_market_outlook": "excellent",
    "admission_difficulty": "high"
  }},
  {{
    "rank": 2,
    ...
  }},
  {{
    "rank": 3,
    ...
  }}
]
"""
    try:
        text = await _gemini(prompt)
        majors = _extract_json(text)
        if not isinstance(majors, list):
            majors = [majors]
        return {"top_majors": majors[:3]}
    except Exception as e:
        return {"top_majors": [], "error": str(e), "raw": text if 'text' in dir() else ""}


# ── Module 2: Travel Times ─────────────────────────────────────────────────────
# Implemented in services/travel_service.py — called from workers/tasks.py

async def run_travel_times(job_id: str, profile: dict) -> dict:
    """Delegate to travel_service for ORS-based travel time calculation."""
    from app.services.travel_service import calculate_travel_times
    return await calculate_travel_times(profile)


# ── Module 3: Internships ─────────────────────────────────────────────────────

async def run_internships(job_id: str, profile: dict) -> dict:
    """Use Gemini to suggest internship types and companies by wilaya + domain."""
    p = profile.get("personal", {})
    i = profile.get("interests", {})
    loc = profile.get("location", {})
    wilaya_code = p.get("wilaya_code", 16)
    domains = i.get("domains", [])
    sector = i.get("sector_preference", "both")
    lang = profile.get("preferences", {}).get("resource_language", "french")

    prompt = f"""You are an Algerian career advisor. A student in wilaya {wilaya_code} is looking for
internship opportunities in these fields: {', '.join(domains)}.
They prefer the {sector} sector.

Generate a practical internship guide for this student.
Return ONLY valid JSON — no text outside the JSON.

{{
  "internship_types": [
    {{
      "type": "Stage de fin d'études",
      "duration": "4-6 mois",
      "when_to_apply": "Année 4-5",
      "typical_companies": ["Company A", "Company B"],
      "how_to_find": "Specific advice for Algeria"
    }}
  ],
  "top_employers_by_sector": [
    {{
      "sector": "tech",
      "companies": ["Djezzy", "Ooredoo", "Mobilis", "SPA", "Algérie Télécom"],
      "application_tips": "Specific tip"
    }}
  ],
  "platforms": [
    {{
      "name": "Emploitic",
      "url": "https://www.emploitic.com",
      "best_for": "General jobs and internships in Algeria"
    }},
    {{
      "name": "LinkedIn",
      "url": "https://www.linkedin.com",
      "best_for": "Networking and international companies"
    }}
  ],
  "local_tips": "Specific advice for wilaya {wilaya_code} students",
  "language": "{lang}"
}}"""

    try:
        text = await _gemini(prompt)
        data = _extract_json(text)
        return {"internship_guide": data, "wilaya_code": wilaya_code, "domains": domains}
    except Exception as e:
        return {"internship_guide": {}, "error": str(e)}


# ── Module 4: Resources ────────────────────────────────────────────────────────

import os

async def run_resources(job_id: str, profile: dict) -> dict:
    """Curate learning resources personalized by language, major interests, and budget."""
    i = profile.get("interests", {})
    prefs = profile.get("preferences", {})
    a = profile.get("academic", {})
    domains = i.get("domains", [])
    lang = prefs.get("resource_language", "french")
    has_internet = prefs.get("has_internet", True)
    can_pay = prefs.get("can_afford_paid", False)
    learning_style = prefs.get("learning_style", [])
    bac_stream = a.get("bac_stream", "sciences")
    goal = i.get("short_term_goal", "get_job")
    weak_subjects = a.get("weak_subjects", [])
    strong_subjects = a.get("strong_subjects", [])
    current_major = str(a.get("current_major", "")).lower()

    resource_filter = "free only (no paid resources)" if not can_pay else "mix of free and paid"
    access_filter = "offline resources only (books, PDFs)" if not has_internet else "online and offline"
    style_context = f"Learning style: {', '.join(learning_style)}" if learning_style else ""

    # Check if student is in CPST / Prepa
    is_cpst = "cpst" in current_major or "prepa" in current_major or "prépa" in current_major
    cpst_context = ""
    if is_cpst:
        try:
            cpst_file = "data/cpst_resources.json"
            if os.path.exists(cpst_file):
                with open(cpst_file, "r", encoding="utf-8") as f:
                    cpst_data = json.load(f)
                # Convert a small portion or just stringify the json for LLM to pick from
                cpst_context = f"\nThis student is in CPST (Classes Préparatoires). Their weak subjects are: {', '.join(weak_subjects)}.\n"
                cpst_context += f"Their strong subjects are: {', '.join(strong_subjects)}.\n"
                cpst_context += "IMPORTANT: Use the following scraped CPST resource links to highly suggest specific local CPST resources for their weak subjects:\n"
                cpst_context += json.dumps(cpst_data, ensure_ascii=False) + "\n"
        except Exception as e:
            print(f"Error loading CPST resources: {e}")

    prompt = f"""You are an educational resource curator specialized in Algeria and Francophone Africa.

Curate a personalized learning resource list for a student with these needs:
- Interest domains: {', '.join(domains)}
- Bac stream: {bac_stream}
- Career goal: {goal}
- Preferred language: {lang}
- Budget: {resource_filter}
- Access: {access_filter}
- {style_context}
{cpst_context}

Return ONLY valid JSON:
{{
  "categories": [
    {{
      "category": "Cours en ligne / Specific Subject",
      "resources": [
        {{
          "name": "Resource name",
          "type": "video | book | podcast | course | community | tool",
          "url": "https://...",
          "language": "{lang}",
          "cost": "free | freemium | paid",
          "description": "What this teaches and why it's recommended",
          "best_for": "What learning style or goal this serves"
        }}
      ]
    }}
  ],
  "study_plan_tips": ["Tip 1 for this specific student", "Tip 2"],
  "algerian_resources": [
    {{
      "name": "Resource specific to Algeria",
      "description": "What it is",
      "url": "if available"
    }}
  ]
}}

Include at least 3 categories with 2-4 resources each. Make sure resources match the language preference ({lang}).
For 'visual' learners prioritize YouTube channels and video courses.
For 'reading' learners prioritize books and articles.
If the student is in CPST, you MUST include a category 'CPST Resources' with specific links from the provided data matching their weaknesses.
"""

    try:
        text = await _gemini(prompt)
        data = _extract_json(text)
        return {
            "resources": data,
            "filters": {
                "language": lang,
                "free_only": not can_pay,
                "offline_capable": not has_internet,
                "learning_style": learning_style,
                "is_cpst": is_cpst
            }
        }
    except Exception as e:
        return {"resources": {}, "error": str(e)}


# ── Module 5: Study Plan ───────────────────────────────────────────────────────

async def run_study_plan(job_id: str, profile: dict) -> dict:
    """Generate a semester-by-semester study plan personalized to the student."""
    a = profile.get("academic", {})
    i = profile.get("interests", {})
    prefs = profile.get("preferences", {})
    loc = profile.get("location", {})
    domains = i.get("domains", [])
    goal = i.get("short_term_goal", "get_job")
    study_hours = prefs.get("study_hours_per_day", 4)
    learning_style = prefs.get("learning_style", [])
    lang = prefs.get("resource_language", "french")
    bac_stream = a.get("bac_stream", "sciences")
    bac_avg = a.get("bac_average", 12)
    enrolled = a.get("currently_enrolled", False)
    current_year = a.get("current_year", 1) if enrolled else 1

    starting_context = f"currently in year {current_year} of {a.get('current_major', 'university')}" if enrolled else "about to start university"

    prompt = f"""You are an Algerian academic advisor. Create a personalized multi-semester study plan.

Student context:
- Bac stream: {bac_stream} (average: {bac_avg}/20)
- Domains of interest: {', '.join(domains)}
- Career goal: {goal}
- Studies status: {starting_context}
- Study hours available per day: {study_hours}
- Learning style: {', '.join(learning_style) if learning_style else 'mixed'}
- Preferred language: {lang}
- Willing to relocate: {loc.get('willing_to_relocate', 'no')}

Generate a realistic, actionable 3-year study plan for Algerian university context.
Return ONLY valid JSON:
{{
  "overview": "Brief 2-sentence plan summary",
  "total_years": 3,
  "weekly_study_hours": {study_hours * 5},
  "semesters": [
    {{
      "year": 1,
      "semester": 1,
      "theme": "Foundations",
      "focus_areas": ["Area 1", "Area 2"],
      "weekly_schedule": {{
        "monday": "What to study",
        "tuesday": "What to study",
        "wednesday": "What to study",
        "thursday": "What to study",
        "friday": "What to study",
        "weekend": "Review + projects"
      }},
      "monthly_milestones": [
        "Month 1: Complete X",
        "Month 2: Complete Y",
        "Month 3: Complete Z"
      ],
      "key_skills_to_develop": ["Skill 1", "Skill 2"],
      "recommended_projects": ["Project idea aligned with field"],
      "self_assessment_checklist": ["Can I do X?", "Do I understand Y?"]
    }}
  ],
  "career_milestones": [
    {{
      "year": 2,
      "milestone": "First internship",
      "how_to_prepare": "Specific preparation steps"
    }}
  ],
  "advice_for_algeria": "Specific advice considering Algerian university system and job market"
}}
"""

    try:
        text = await _gemini(prompt)
        data = _extract_json(text)
        return {
            "study_plan": data,
            "profile_summary": {
                "bac_stream": bac_stream,
                "goal": goal,
                "study_hours_per_day": study_hours,
            }
        }
    except Exception as e:
        return {"study_plan": {}, "error": str(e)}
