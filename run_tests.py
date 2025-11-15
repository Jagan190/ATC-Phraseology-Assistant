"""
run_tests.py

Run simple integration tests against a running ATC Phraseology Assistant flask app.

Requirements:
    pip install requests beautifulsoup4

Usage:
    1. Start your Flask app (python app.py) so it is serving at http://localhost:7860
    2. Run this script: python run_tests.py

What it does:
    - GET /  (home)
    - POST /  to generate a phrase for several templates (with sample fields)
    - GET /test  (test page) and download any audio links it exposes
    - GET /practice to obtain a practice prompt, then POST /practice with a sample answer and evaluate similarity
    - Save successful outputs and audio in ./test_output/
"""

import os
import sys
import time
import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

BASE = os.getenv("ATC_APP_URL", "http://localhost:7860")
OUTDIR = "test_output"
os.makedirs(OUTDIR, exist_ok=True)

S = requests.Session()
S.headers.update({"User-Agent": "ATC-TestClient/1.0"})

def save_url_to_file(url, outpath):
    try:
        r = S.get(url, timeout=15)
        r.raise_for_status()
        with open(outpath, "wb") as f:
            f.write(r.content)
        print(f"Saved {url} -> {outpath}")
        return True
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return False

def check_home():
    url = BASE + "/"
    print("\n[HOME] GET", url)
    r = S.get(url, timeout=10)
    r.raise_for_status()
    if "<title>ATC Phraseology Assistant" in r.text or "ATC Phraseology Assistant" in r.text:
        print("Home page OK")
    else:
        print("Home page content unexpected")
    return r.text

def post_generate_sample():
    url = BASE + "/"
    samples = [
        # (template_key, form-fields)
        ("clearance_to_land", {"field_runway": "27", "field_type": "medium", "field_suffix": "Remain on tower frequency."}),
        ("taxi_for_departure", {"field_runway": "18", "field_route": "taxiway A then B", "field_hold_short": "runway 18"}),
        ("takeoff_clearance", {"field_runway": "36", "field_wind_dir": "two three zero", "field_wind_kts": "14"}),
        ("frequency_change", {"field_agency": "Departure", "field_freq": "119.1"}),
        ("altitude_clearance", {"field_alt": "5000"}),
    ]
    results = []
    for tmpl, fields in samples:
        data = {"template": tmpl}
        data.update(fields)
        print(f"\n[GEN] POST {url} template={tmpl} fields={fields}")
        r = S.post(url, data=data, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        # look for generated phrase card
        gen_card = soup.find("div", class_="card")
        gen_text = None
        if gen_card:
            gen_text = gen_card.get_text(separator=" ", strip=True)
        # find audio source if present
        audio_src = None
        audio_tag = soup.find("audio")
        if audio_tag:
            src = audio_tag.find("source")
            if src and src.get("src"):
                audio_src = urljoin(BASE, src.get("src"))
        print("Generated:", gen_text)
        if audio_src:
            outname = os.path.join(OUTDIR, f"gen_{tmpl}.mp3")
            save_url_to_file(audio_src, outname)
        results.append((tmpl, gen_text, audio_src))
    return results

def test_testpage():
    url = BASE + "/test"
    print("\n[TEST PAGE] GET", url)
    r = S.get(url, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    cards = soup.find_all("div", class_="card")
    print(f"Found {len(cards)} test cards")
    media_links = []
    for idx, card in enumerate(cards):
        text = card.get_text(separator=" ", strip=True)
        audio = card.find("audio")
        src = None
        if audio:
            s = audio.find("source")
            if s and s.get("src"):
                src = urljoin(BASE, s.get("src"))
                outname = os.path.join(OUTDIR, f"testcard_{idx}.mp3")
                save_url_to_file(src, outname)
        media_links.append((text, src))
    return media_links

def practice_cycle():
    url = BASE + "/practice"
    print("\n[PRACTICE] GET", url)
    r = S.get(url, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # try extract the prompt id and expected phrase (expected displayed after submission; but we will find prompt data)
    # There is a hidden input only after GET? The page template shows prompt['id'] in prompt context.
    # We'll attempt to find the prompt id inside the form hidden input or the prompt text.
    prompt_id = None
    prompt_block = soup.find("div", class_="card")
    prompt_data = None
    if prompt_block:
        # try to find the prompt 'id' displayed as text in small block (prompt['data'])
        prompt_text = prompt_block.get_text(separator=" ", strip=True)
        print("Prompt block:", prompt_text[:200])
    # There may not be a hidden input on GET (template uses hidden when POSTing). Find by scanning the page for "id" in prompt JSON
    # Fallback: parse the small line with "Data: {..}" and extract JSON-like substring
    data_line = soup.find("div", class_="text-muted small")
    if data_line:
        print("Prompt data (displayed):", data_line.text.strip())
    # To POST, we need a prompt id. The template stores it in the form hidden input when GET present.
    hidden = soup.find("input", {"name": "prompt_id"})
    if hidden and hidden.get("value"):
        prompt_id = hidden.get("value")
    else:
        # fallback: parse header title in card to map to known prompts by name
        header = prompt_block.find("strong")
        if header:
            # header likely contains the prompt id text like 'clearance_to_land'
            headertext = header.parent.get_text(separator=" ", strip=True)
            # we attempt to match with known PRACTICE_PROMPTS
            for p in requests_practice_list():
                if p['id'].replace('_', ' ').lower() in headertext.lower() or p['id'] in headertext.lower():
                    prompt_id = p['id']
                    break

    if not prompt_id:
        # fallback: pick first known prompt id from PRACTICE_PROMPTS defined in server (we don't have that server-side list,
        # so use a common default; the server will reject unknown and return an error)
        prompt_id = "clearance_to_land"
        print("No prompt_id found in page; fallback to", prompt_id)

    # Provide a reasonable answer string based on prompt id (simple mapping)
    sample_answers = {
        "clearance_to_land": "Cleared to land two eight, medium traffic to follow. Remain on tower frequency.",
        "taxi_for_departure": "Taxi to runway 18 via taxiway A then B. Hold short of runway 18.",
        "takeoff_clearance": "Cleared for takeoff runway three six, wind two two zero at 12 knots.",
        "frequency_change": "Contact Departure on 119.1 when airborne.",
        "altitude_clearance": "Climb and maintain 6000 feet.",
    }
    user_answer = sample_answers.get(prompt_id, "Cleared to land runway 27.")

    print(f"POST /practice with prompt_id={prompt_id} user_text={user_answer[:80]}")
    post = S.post(url, data={"prompt_id": prompt_id, "user_text": user_answer}, timeout=15)
    post.raise_for_status()
    soup2 = BeautifulSoup(post.text, "html.parser")
    # find result text
    result = None
    res_elem = soup2.find(lambda tag: tag.name == "h4" and "Result" in tag.text)
    if res_elem:
        result = res_elem.get_text(strip=True)
        print("Practice result header:", result)
    score_elem = soup2.find(text=lambda t: "Similarity score:" in t if t else False)
    if score_elem:
        print(score_elem.strip())
    # if expected phrase displayed
    expect_card = soup2.find("div", class_="card", string=lambda s: s and "Expected phrase" in s)
    # instead we search for the card that contains "Expected phrase:"
    expected_div = soup2.find(lambda tag: tag.name == "div" and tag.get_text().strip().startswith("Expected phrase"))
    if expected_div:
        print("Expected block found.")
    # try to find audio source
    audio_src = None
    audio_tag = soup2.find("audio")
    if audio_tag:
        src = audio_tag.find("source")
        if src and src.get("src"):
            audio_src = urljoin(BASE, src.get("src"))
            save_url_to_file(audio_src, os.path.join(OUTDIR, "practice_expected.mp3"))

    return {"prompt_id": prompt_id, "user_answer": user_answer, "result_snippet": result, "audio": audio_src}

def requests_practice_list():
    # local stub of practice prompts to help matching (should mirror your server PRACTICE_PROMPTS)
    return [
        {'id': 'clearance_to_land', 'data': {'runway': 'two eight', 'type': 'medium', 'suffix': 'Remain on tower frequency.'}},
        {'id': 'taxi_for_departure', 'data': {'runway': 'one eight', 'route': 'taxiway B then A', 'hold_short': 'runway one eight'}},
        {'id': 'takeoff_clearance', 'data': {'runway': 'three six', 'wind_dir': 'two two zero', 'wind_kts': '12'}},
        {'id': 'frequency_change', 'data': {'agency': 'Departure', 'freq': '119.1'}},
        {'id': 'altitude_clearance', 'data': {'alt': '6000'}},
    ]

def main():
    print("Starting tests against:", BASE)
    try:
        home_html = check_home()
    except Exception as e:
        print("Failed to reach home page. Is the Flask app running at", BASE, "? Error:", e)
        sys.exit(1)

    # test generate phrases
    try:
        gen_results = post_generate_sample()
        print("\nGenerated phrases:", [(g[0], bool(g[1])) for g in gen_results])
    except Exception as e:
        print("Error during generation test:", e)

    # test test page
    try:
        media = test_testpage()
        print("\nTest page media found:", len([m for m in media if m[1]]))
    except Exception as e:
        print("Error during test page:", e)

    # test practice flow
    try:
        pract = practice_cycle()
        print("\nPractice cycle result:", pract)
    except Exception as e:
        print("Error during practice cycle:", e)

    print("\nAll tests finished. Outputs were saved to:", OUTDIR)

if __name__ == "__main__":
    main()
