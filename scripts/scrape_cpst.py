import httpx
from bs4 import BeautifulSoup
import json
import os

BASE_URL = "https://cpst.netlify.app"
SEMESTERS = ["semestre-1", "semestre-2", "semestre-3", "semestre-4"]
OUTPUT_FILE = "data/cpst_resources.json"

def scrape():
    results = {}
    
    with httpx.Client() as client:
        for sem in SEMESTERS:
            print(f"Scraping {sem}...")
            url = f"{BASE_URL}/{sem}"
            try:
                response = client.get(url)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                
                # We'll try to group links under headings (h3, h4)
                resources = []
                current_category = "General"
                
                for element in soup.find_all(['h3', 'h4', 'a']):
                    if element.name in ['h3', 'h4']:
                        current_category = element.get_text(strip=True)
                    elif element.name == 'a':
                        href = element.get('href')
                        text = element.get_text(strip=True)
                        if href and text and href.startswith('http') and BASE_URL not in href:
                            resources.append({
                                "category": current_category,
                                "name": text,
                                "url": href
                            })
                
                # Try to deduplicate or just append
                results[sem] = resources
            except Exception as e:
                print(f"Failed to scrape {sem}: {e}")
                
    # Save the output
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(results)} semesters to {OUTPUT_FILE}")

if __name__ == "__main__":
    scrape()
