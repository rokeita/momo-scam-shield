const API = (window.SCAM_API_BASE || "").replace(/\/$/, "");
const $ = (id) => document.getElementById(id);

let PATTERNS = [];
fetch("patterns.json").then(r => r.json()).then(p => (PATTERNS = p)).catch(() => {});

const SAMPLES = [
  "Y'ello! Congratulations, your number has won GHS 5,000 in the MTN MoMo 10x promo. Send GHS 50 airtime credit to 0550001122 to release your winnings today.",
  "Hello, I mistakenly sent GHS 1,200 to your MoMo number by error. Please send it back urgently, my child's school fees depend on it.",
  "Your MoMo account balance is GHS 230.50 as at 12:04 PM.txn 8927441. MTN MoMo. Dial *170# for details."
];
$("samples").innerHTML = SAMPLES.map((s, i) => `<button class="chip" data-i="${i}">Try sample ${i + 1}</button>`).join("");
$("samples").addEventListener("click", (e) => {
  const b = e.target.closest(".chip"); if (!b) return;
  $("msg").value = SAMPLES[+b.dataset.i];
});

function prescreen(text) {
  const low = text.toLowerCase();
  return PATTERNS.filter(p => p.keywords.some(k => low.includes(k)));
}

function render(res, offline) {
  $("result").hidden = false;
  const badge = $("badge");
  badge.textContent = res.verdict === "scam" ? "SCAM" : res.verdict === "safe" ? "LIKELY SAFE" : "CAUTION";
  badge.className = "badge " + res.verdict;
  $("pattern").textContent = (res.scam_pattern ? res.scam_pattern + " · " : "") + (res.confidence != null ? Math.round(res.confidence * 100) + "% confidence" : "");
  $("explain").textContent = res.explanation || "";
  const fill = (id, arr) => { $(id).innerHTML = (arr || []).map(x => `<li>${x}</li>`).join(""); };
  fill("flags", res.red_flags);
  fill("todo", res.what_to_do);
  const flags = $("flags"), todoEl = $("todo");
  const twiEl = $("twi");
  twiEl.textContent = res.twi_summary ? "Twi: " + res.twi_summary : "";
  twiEl.style.display = res.twi_summary ? "" : "none";
  const colsEl = document.querySelector("#result .cols");
  colsEl.style.display = (flags.children.length || todoEl.children.length) ? "" : "none";
  $("footNote").textContent = offline
    ? "Offline pre-screen verdict from the pattern library. The live AI verdict is unavailable right now."
    : res.source === "ai" ? "AI verdict" + (res.verified_by_second_pass ? ", double-checked by a second pass" : "") + "."
    : "Pre-screen verdict from the pattern library.";
  $("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

$("copyBtn").addEventListener("click", () => {
  const lines = [$("badge").textContent, $("explain").textContent,
    "Red flags:", ...[...$("flags").children].map(li => "- " + li.textContent),
    "What to do:", ...[...$("todo").children].map(li => "- " + li.textContent)];
  navigator.clipboard.writeText(lines.join("\n"));
});

$("checkBtn").addEventListener("click", async () => {
  const text = $("msg").value.trim();
  if (text.length < 5) { $("msg").focus(); return; }
  const btn = $("checkBtn"); btn.disabled = true; btn.textContent = "Checking…";
  const hits = prescreen(text);
  try {
    if (API) {
      const r = await fetch(API + "/api/check", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
      });
      if (!r.ok) throw new Error("api " + r.status);
      render(await r.json(), false);
    } else {
      throw new Error("no api");
    }
  } catch {
    if (hits.length) {
      const p = hits[0];
      render({ verdict: "scam", confidence: 0.6, scam_pattern: p.name, red_flags: p.red_flags, what_to_do: [p.safe_response],
        explanation: "Matched a known scam pattern in the library." }, true);
    } else {
      render({ verdict: "caution", confidence: 0.3, explanation: "No library pattern matched. Until the AI check is connected, treat unknown money messages with care: never share your MoMo PIN, and verify with the official line." }, true);
    }
  }
  btn.disabled = false; btn.textContent = "Check this message";
});

if (API) { $("modeChip").textContent = "AI + library"; $("modeChip").style.color = "var(--green)"; }
