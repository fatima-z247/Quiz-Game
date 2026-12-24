const $ = (selector) => document.querySelector(selector);
let questions = [], current = 0, attemptId = null, selectedOption = null;

async function api(url, options = {}) {
  const response = await fetch(url, {
    credentials: "same-origin",
    headers: {"Content-Type": "application/json", ...(options.headers || {})},
    ...options
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || "Something went wrong.");
  return body;
}
function message(text) { $("#auth-message").textContent = text; }
function showGame() { $("#auth").hidden = true; $("#game").hidden = false; loadCategories(); loadHistory(); }
async function loadCategories() {
  const data = await api("/categories");
  $("#category").innerHTML = data.categories.map(c => `<option value="${c.category_id}">${escapeHtml(c.name)}</option>`).join("");
}
async function loadHistory() {
  try {
    const data = await api("/attempts");
    $("#history").innerHTML = data.attempts.map(a => `<p>Attempt #${a.attempt_id}: ${a.completed_at ? a.score + "/" + a.total_questions : "Not completed"}</p>`).join("") || "<p>No quiz attempts yet.</p>";
  } catch (_) { $("#history").textContent = "Log in to view your previous scores."; }
}
async function loadBoard() {
  const data = await api("/leaderboard");
  $("#leaderboard").innerHTML = data.leaderboard.map(x => `<li>${escapeHtml(x.username)} — ${x.total_score} points</li>`).join("") || "<li>No scores yet.</li>";
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
$("#login-form").addEventListener("submit", async e => {
  e.preventDefault(); const data = Object.fromEntries(new FormData(e.currentTarget));
  try { await api("/auth/login", {method:"POST", body:JSON.stringify(data)}); showGame(); message(""); }
  catch (err) { message(err.message); }
});
$("#register-form").addEventListener("submit", async e => {
  e.preventDefault(); const data = Object.fromEntries(new FormData(e.currentTarget));
  try { await api("/auth/register", {method:"POST", body:JSON.stringify(data)}); showGame(); message(""); }
  catch (err) { message(err.message); }
});
$("#logout").addEventListener("click", async () => {
  await api("/auth/logout", {method:"POST"}); $("#game").hidden = true; $("#auth").hidden = false;
});
$("#start").addEventListener("click", async () => {
  try {
    const data = await api("/attempts", {method:"POST", body:JSON.stringify({category_id:Number($("#category").value)})});
    attemptId = data.attempt_id; questions = data.questions; current = 0; $("#result").hidden = true; $("#quiz").hidden = false; renderQuestion();
  } catch (err) { alert(err.message); }
});
function renderQuestion() {
  const q = questions[current]; selectedOption = null;
  $("#progress").textContent = `QUESTION ${current + 1} OF ${questions.length}`;
  $("#question").textContent = q.question;
  $("#options").innerHTML = q.options.map(o => `<label class="option"><input type="radio" name="answer" value="${o.id}"> ${escapeHtml(o.option)}</label>`).join("");
  $("#next").textContent = current === questions.length - 1 ? "Finish quiz" : "Submit answer";
}
$("#next").addEventListener("click", async () => {
  const chosen = document.querySelector('input[name="answer"]:checked');
  if (!chosen) { alert("Please select an answer."); return; }
  const q = questions[current];
  try {
    await api(`/attempts/${attemptId}/answers`, {method:"POST", body:JSON.stringify({question_id:q.id, selected_option_id:Number(chosen.value)})});
    current++;
    if (current < questions.length) renderQuestion();
    else {
      const result = await api(`/attempts/${attemptId}/submit`, {method:"POST"});
      $("#quiz").hidden = true; $("#result").hidden = false;
      $("#result").textContent = `Your score: ${result.score}/${result.total_questions}`;
      loadHistory(); loadBoard();
    }
  } catch (err) { alert(err.message); }
});
$("#refresh-board").addEventListener("click", () => loadBoard().catch(err => alert(err.message)));
loadBoard().catch(() => {});
api("/auth/me").then(showGame).catch(() => {});
