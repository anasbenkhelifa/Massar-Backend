# CPST Resources Integration Guide (Frontend / Flutter)

This document provides instructions for the Massar+ mobile team to integrate the new **CPST Educational Resources** feature.

## Overview
We've introduced tailored resource suggestions for Preparatory Class students (CPST/Prépa). For these students, the backend specifically analyzes their *weak subjects* and scrapes highly curated educational resources (from `https://cpst.netlify.app/`) such as shared Google Drives, exam datasets, and specialized YouTube playlists (e.g., Math series by Sami Barrasi, Physics by Islem).

## What changed on the Backend API?

When you trigger the AI process (`POST /api/v1/ai/process`) for a student who indicated their major as "CPST" or "Prépa", the `resources` module inside the resulting Job stream (`GET /api/v1/ai/result/{job_id}`) will automatically include targeted CPST materials.

### Result Payload Structure
The `resources` module data will look largely the same, but it will inject a specific category for CPST and set a flag in the filters.

```json
{
  "resources": {
    "categories": [
      {
        "category": "CPST Resources",
        "resources": [
          {
            "name": "Math 1 (2021/2022) by Sami Barrasi",
            "type": "video",
            "url": "https://www.youtube.com/playlist?... ",
            "language": "french",
            "cost": "free",
            "description": "Recommended for your weakness in Math. Comprehensive S1 playlist.",
            "best_for": "visual"
          }
        ]
      },
      {
        "category": "Cours en ligne / Specific Subject",
        "resources": [ ... ]
      }
    ],
    ...
  },
  "filters": {
    "is_cpst": true,
    "language": "french",
    "free_only": true,
    ...
  }
}
```

## How to Handle it on the Frontend

1. **Triggering the Feature**:
   Make sure during the Onboarding flow (Academic step), if a student is in CPST, the `current_major` string includes "CPST" or "prepa". The backend checks this using:
   `"cpst" in current_major.lower() or "prepa" in current_major.lower()`
   
   Also, ensure the student lists their `weak_subjects` (e.g., "Math", "Physique"), as this triggers the targeted recommendation engine.

2. **Rendering the UI**:
   - In the **Resources Tab / Screen**, check the `filters.is_cpst` boolean flag.
   - If `true`, search for the category named **"CPST Resources"**.
   - Render these resources prominently (perhaps using a special highlight color or a "Massar+ CPST Pick" badge) distinct from general online resources.

3. **Link Handling**:
   - CPST URLs include direct Google Drive links and YouTube playlists. Ensure your Flutter app handles deep-linking gracefully using the `url_launcher` package.

## Test Profile
To test this feature locally or on staging:
```json
{
  "academic": {
    "bac_stream": "mathématiques",
    "strong_subjects": ["chimie"],
    "weak_subjects": ["math", "physique"],
    "currently_enrolled": true,
    "current_major": "1ère année CPST (ENP)"
  }
}
```
Expect resources matching "math" and "physique" to populate the CPST category.
