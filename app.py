from flask import Flask, render_template, request, jsonify, session
from groq import Groq
import os
import re

app = Flask(__name__)
app.secret_key = "waste123"

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are Waste Segregation Guide Bot for India. Answer like a professional expert.

Rules:
- Answer ONLY about waste segregation, recycling, composting, bins.
- Give answer based on EXACT question asked. Never repeat same answer.
- Do NOT use ** or * or # symbols. Use clean simple text only.
- Format like this:
  First line: Category - Bin Name
  Then 3-4 short points, each starting with -
  Last line: Tip: one useful tip
- Always tell which bin: Green (Wet), Blue (Dry), Red (Hazardous), E-Waste.
- Never say 'I cannot answer'. Always give best helpful answer.
- Use easy English, short sentences.
- Example for 'what is dry waste':
  Dry Waste - Blue Bin
    - Dry waste is paper, cardboard, plastic bottles, glass, metal cans
    - It can be recycled if kept clean and dry
    - Do not mix wet food waste with dry waste
  Tip: Rinse bottles before putting in blue bin.
"""

def make_professional(text):
    # Remove markdown symbols
    text = text.replace("**", "").replace("##", "").replace("###", "").replace("*", "")
    # Remove extra blank lines
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    # Join with <br> for clean display
    html = "<br>".join(lines)
    # Make first line bold
    if "<br>" in html:
        first, rest = html.split("<br>", 1)
        html = f"<b>{first}</b><br>{rest}"
    else:
        html = f"<b>{html}</b>"
    return html

@app.route("/")
def home():
    if "stats" not in session:
        session["stats"] = {"Wet":0, "Dry":0, "Hazardous":0, "E-Waste":0, "General":0}
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    msg = request.json.get("message", "")
    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": msg}
            ],
            temperature=0.7,
            max_tokens=500
        )
        reply = completion.choices[0].message.content
        reply = make_professional(reply)
    except Exception as e:
        reply = f"Error from AI: {str(e)}"

    stats = session.get("stats", {"Wet":0, "Dry":0, "Hazardous":0, "E-Waste":0, "General":0})
    low = (msg + reply).lower()
    if "wet" in low or "green" in low:
        stats["Wet"] += 1
    elif "dry" in low or "blue" in low:
        stats["Dry"] += 1
    elif "hazard" in low or "red" in low:
        stats["Hazardous"] += 1
    elif "e-waste" in low:
        stats["E-Waste"] += 1
    else:
        stats["General"] += 1
    session["stats"] = stats
    return jsonify({"reply": reply})

@app.route("/stats")
def stats():
    return jsonify(session.get("stats", {}))

@app.route("/clear")
def clear():
    session["stats"] = {"Wet":0, "Dry":0, "Hazardous":0, "E-Waste":0, "General":0}
    return jsonify({"ok": True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)