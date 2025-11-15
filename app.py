import os
import random
import uuid
from difflib import SequenceMatcher
from flask import Flask, render_template, request, url_for

# Optional: text-to-speech
try:
    from gtts import gTTS
except Exception:
    gTTS = None

app = Flask(__name__)
PROJECT_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_DIR = os.path.join(PROJECT_DIR, 'static')
os.makedirs(STATIC_DIR, exist_ok=True)

# --- Phraseology templates ---
PHRASE_TEMPLATES = {
    'clearance_to_land': (
        "Cleared to land {runway}, {type} traffic to follow. {suffix}",
        {'type': 'light/medium/heavy traffic', 'suffix': ''}
    ),
    'taxi_for_departure': (
        "Taxi to runway {runway} via {route}. Hold short of {hold_short}.",
        {'route': 'taxiway A, B', 'hold_short': 'runway {runway}'}
    ),
    'takeoff_clearance': (
        "Cleared for takeoff runway {runway}, wind {wind_dir} at {wind_kts} knots.",
        {'wind_dir': 'two three zero', 'wind_kts': 'ten'}
    ),
    'frequency_change': (
        "Contact {agency} on {freq} when airborne.",
        {'agency': 'Departure', 'freq': '118.5'}
    ),
    'position_reporting': (
        "Report leaving {fix}, estimating {fix2} at {time}.",
        {'fix': 'HILLY', 'fix2': 'BIG', 'time': 'two zero three zero'}
    ),
    'altitude_clearance': (
        "Climb and maintain {alt} feet.",
        {'alt': '5000'}
    ),
    'hold_clearance': (
        "Hold at {fix} as published, expect further clearance at {time}.",
        {'fix': 'VOR', 'time': 'one five minutes'}
    ),
}

# Example practice prompts
PRACTICE_PROMPTS = [
    {'id': 'clearance_to_land', 'data': {'runway': 'two eight', 'type': 'medium', 'suffix': 'Remain on tower frequency.'}},
    {'id': 'taxi_for_departure', 'data': {'runway': 'one eight', 'route': 'taxiway B then A', 'hold_short': 'runway one eight'}},
    {'id': 'takeoff_clearance', 'data': {'runway': 'three six', 'wind_dir': 'two two zero', 'wind_kts': '12'}},
    {'id': 'frequency_change', 'data': {'agency': 'Departure', 'freq': '119.1'}},
    {'id': 'altitude_clearance', 'data': {'alt': '6000'}},
]


def fill_template(template_key, values=None):
    """Fill a phrase template with provided values."""
    if template_key not in PHRASE_TEMPLATES:
        return None
    tmpl, defaults = PHRASE_TEMPLATES[template_key]
    vals = dict(defaults)
    if values:
        vals.update(values)
    try:
        return tmpl.format(**vals)
    except:
        return tmpl


def similarity(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def generate_tts(text, prefix='tts'):
    """Generate an mp3 in static/ using gTTS."""
    if gTTS is None:
        return None
    try:
        filename = f"{prefix}_{uuid.uuid4().hex}.mp3"
        path = os.path.join(STATIC_DIR, filename)
        gTTS(text=text, lang='en').save(path)
        return filename
    except Exception as e:
        print("TTS error:", e)
        return None


@app.route('/', methods=['GET', 'POST'])
def index():
    generated = None
    audio = None

    if request.method == 'POST':
        tmpl = request.form.get('template')

        # gather dynamic fields (field_x)
        values = {}
        for k, v in request.form.items():
            if k.startswith("field_") and v.strip():
                values[k.replace("field_", "")] = v.strip()

        generated = fill_template(tmpl, values)

        if generated and gTTS:
            audio = generate_tts(generated, prefix="phrase")

    return render_template('index.html',
                           templates=PHRASE_TEMPLATES,
                           generated=generated,
                           audio=audio)


@app.route('/practice', methods=['GET', 'POST'])
def practice():
    prompt = None
    expected = None
    user_text = None
    score = None
    result = None
    audio = None

    if request.method == "GET":
        # pick random training prompt
        p = random.choice(PRACTICE_PROMPTS)
        prompt = p
        expected = fill_template(p['id'], p['data'])

        if expected and gTTS:
            audio = generate_tts(expected, prefix="practice_expected")

        return render_template("practice.html",
                               prompt=prompt,
                               expected=expected,
                               audio=audio)

    # POST (checking student's answer)
    prompt_id = request.form.get("prompt_id")
    user_text = request.form.get("user_text", "").strip()

    # find original prompt
    p = next((x for x in PRACTICE_PROMPTS if x["id"] == prompt_id), None)
    if not p:
        return "Invalid prompt ID."

    expected = fill_template(p["id"], p["data"])
    score = similarity(user_text, expected)

    if score > 0.85:
        result = "Excellent"
    elif score > 0.65:
        result = "Good — minor differences"
    else:
        result = "Needs practice"

    if expected and gTTS:
        audio = generate_tts(expected, prefix="practice_expected")

    return render_template("practice.html",
                           prompt=p,
                           expected=expected,
                           audio=audio,
                           user_text=user_text,
                           result=result,
                           score=round(score, 2))


if __name__ == "__main__":
    app.run(debug=True, port=7860)
