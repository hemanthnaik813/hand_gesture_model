"""
Flask microservice that accepts a search query and returns a short (1-2 line)
summary using free sources:
  1) DuckDuckGo Instant Answer API (quick facts)
  2) Wikipedia REST summary (fallback)
  3) Optional: light scraping (not included by default)

Run: python app.py
"""

from flask import Flask, request, jsonify
import requests
import wikipedia
import html
import time

app = Flask(__name__)

DUCKDUCKGO_API = "https://api.duckduckgo.com/"

HEADERS = {
    "User-Agent": "hand-gesture-subtitles/1.0 (contact: you@example.com)"
}

def duckduckgo_instant_answer(query):
    params = {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1}
    try:
        r = requests.get(DUCKDUCKGO_API, params=params, headers=HEADERS, timeout=6)
        r.raise_for_status()
        j = r.json()
        # Try AbstractText or Answer
        abstract = j.get("AbstractText", "").strip()
        answer = j.get("Answer", "").strip()
        related_topics = j.get("RelatedTopics", [])
        if answer:
            return html.unescape(answer)
        if abstract:
            # Often AbstractText is multi-sentence. Keep only first 1-2 short sentences.
            return first_two_sentences(abstract)
        # Some instant answers embed content in RelatedTopics; try to extract a small summary
        if related_topics:
            # pick the first with Text field
            for t in related_topics:
                txt = t.get("Text")
                if txt:
                    return first_two_sentences(txt)
        return None
    except Exception as e:
        app.logger.debug("DuckDuckGo error: %s", e)
        return None

def wikipedia_summary(query):
    try:
        # wikipedia library searches then fetches summary
        # limit=2 returns up to 2 sentences
        wikipedia.set_lang("en")
        # attempt a direct page summary
        summary = wikipedia.summary(query, sentences=2, auto_suggest=True, redirect=True)
        return summary
    except Exception as e:
        app.logger.debug("Wikipedia error: %s", e)
        return None

def first_two_sentences(text):
    # naive sentence splitter: split on period, question mark or exclamation
    import re
    parts = re.split(r'(?<=[.!?]) +', text.strip())
    if not parts:
        return text.strip()
    return " ".join(parts[:2]).strip()

@app.route("/api/search", methods=["POST"])
def api_search():
    body = request.get_json() or {}
    query = body.get("query") or ""
    if not query:
        return jsonify({"error": "missing query"}), 400

    start = time.time()
    # 1) Try DuckDuckGo Instant Answer
    ddg = duckduckgo_instant_answer(query)
    if ddg:
        source = "duckduckgo"
        summary = ddg
    else:
        # 2) Try Wikipedia summary
        wiki = wikipedia_summary(query)
        if wiki:
            source = "wikipedia"
            summary = wiki
        else:
            source = "none"
            summary = "No concise result found."

    elapsed = time.time() - start
    return jsonify({
        "query": query,
        "summary": summary,
        "source": source,
        "elapsed_seconds": round(elapsed, 2)
    })

if __name__ == "__main__":
    # Run in dev mode on port 5001
    app.run(host="0.0.0.0", port=5001, debug=True)
