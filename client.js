// client.js: uses Web Speech API (client-side) to get speech -> text.
// Then posts to Node backend /search which forwards to Flask.
// Works in Chrome/Edge (Web Speech API). If not supported, fall back to an input prompt.

const startBtn = document.getElementById("startBtn");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");

const NODE_BACKEND = "/search"; // relative path

async function showResult(json) {
  resultEl.innerHTML = `
    <b>Query:</b> ${json.query} <br/>
    <b>Source:</b> ${json.source} <br/>
    <b>Summary:</b> ${json.summary}
  `;
  // Optionally speak it via SpeechSynthesis
  if ("speechSynthesis" in window) {
    const utter = new SpeechSynthesisUtterance(json.summary);
    window.speechSynthesis.speak(utter);
  }
}

startBtn.onclick = async () => {
  if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
    const fallback = prompt("Speech recognition not available. Type your query:");
    if (!fallback) return;
    statusEl.textContent = "Sending typed query...";
    const r = await fetch(NODE_BACKEND, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: fallback })
    });
    const j = await r.json();
    showResult(j);
    return;
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  statusEl.textContent = "Listening... speak now";
  recognition.start();

  recognition.onresult = async (event) => {
    const text = event.results[0][0].transcript;
    statusEl.textContent = `Recognized: "${text}" — searching...`;

    // send to backend
    const r = await fetch(NODE_BACKEND, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: text })
    });
    const j = await r.json();
    showResult(j);
    statusEl.textContent = "Done. Press button to search again.";
  };

  recognition.onerror = (e) => {
    statusEl.textContent = "Speech recognition error: " + e.error;
  };

  recognition.onend = () => {
    // nothing
  };
};
