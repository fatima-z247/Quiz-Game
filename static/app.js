const $ = (selector) => document.querySelector(selector);
let questions = [], current = 0, attemptId = null, signedInUser = null;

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
function adminMessage(text, isError = false) {
  $("#admin-message").textContent = text;
  $("#admin-message").classList.toggle("error", isError);
}
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
async function showGame(user) {
  signedInUser = user;
  $("#auth").hidden = true;
  $("#game").hidden = false;
  $("#welcome").textContent = `Signed in as ${user.username}`;
  $("#admin").hidden = user.role !== "admin";
  await Promise.all([loadCategories(), loadHistory()]);
  if (user.role === "admin") await loadAdminDashboard();
}
async function loadCategories() {
  const data = await api("/categories");
  const options = data.categories.map(c => `<option value="${c.category_id}">${escapeHtml(c.name)}</option>`).join("");
  $("#category").innerHTML = options || '<option value="">No categories available</option>';
  $("#admin-category").innerHTML = options;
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
async function loadAdminDashboard() {
  try {
    const [questionData, userData, attemptData] = await Promise.all([
      api("/admin/questions"), api("/admin/users"), api("/admin/attempts")
    ]);
    $("#admin-questions").innerHTML = questionData.questions.map(q => {
      const correct = q.options.findIndex(o => o.is_correct);
      return `<article class="admin-row"><div><strong>#${q.id} · ${escapeHtml(q.question)}</strong><p>${escapeHtml(q.category_name)} · ${escapeHtml(q.difficulty)} · ${q.is_active ? "Active" : "Archived"}</p><small>Correct answer: ${escapeHtml(q.options[correct]?.option || "Not set")}</small></div><div class="row-actions">${q.is_active ? `<button class="danger" data-archive-question="${q.id}" type="button">Archive</button>` : ""}</div></article>`;
    }).join("") || "<p>No questions have been added.</p>";
    $("#admin-users").innerHTML = userData.users.map(u => `<article class="admin-row"><div><strong>${escapeHtml(u.username)}</strong><p>${escapeHtml(u.email)} · ${escapeHtml(u.role)}</p></div><div class="row-actions"><span class="status">${u.is_suspended ? "Suspended" : "Active"}</span>${u.user_id !== signedInUser.user_id ? `<button class="secondary" data-suspend-user="${u.user_id}" data-suspended="${u.is_suspended}" type="button">${u.is_suspended ? "Restore" : "Suspend"}</button>` : "<small>Current account</small>"}</div></article>`).join("") || "<p>No accounts found.</p>";
    $("#admin-attempts").innerHTML = attemptData.attempts.map(a => `<article class="admin-row"><div><strong>Attempt #${a.attempt_id}</strong><p>Player ID ${a.user_id ?? "—"} · Category ID ${a.category_id}</p></div><span>${a.completed_at ? a.score + "/" + a.total_questions : "In progress"}</span></article>`).join("") || "<p>No quiz attempts yet.</p>";
    adminMessage("Dashboard refreshed.");
  } catch (err) { adminMessage(err.message, true); }
}
$("#login-form").addEventListener("submit", async e => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.currentTarget));
  try { const result = await api("/auth/login", {method:"POST", body:JSON.stringify(data)}); e.currentTarget.reset(); message(""); await showGame(result.user); }
  catch (err) { message(err.message); }
});
$("#register-form").addEventListener("submit", async e => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.currentTarget));
  try { const result = await api("/auth/register", {method:"POST", body:JSON.stringify(data)}); e.currentTarget.reset(); message(""); await showGame(result.user); }
  catch (err) { message(err.message); }
});
$("#logout").addEventListener("click", async () => {
  try { await api("/auth/logout", {method:"POST"}); signedInUser = null; $("#game").hidden = true; $("#admin").hidden = true; $("#auth").hidden = false; }
  catch (err) { alert(err.message); }
});
$("#start").addEventListener("click", async () => {
  try {
    const data = await api("/attempts", {method:"POST", body:JSON.stringify({category_id:Number($("#category").value)})});
    attemptId = data.attempt_id; questions = data.questions; current = 0;
    $("#result").hidden = true; $("#quiz").hidden = false; renderQuestion();
  } catch (err) { alert(err.message); }
});
function renderQuestion() {
  const q = questions[current];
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
      await Promise.all([loadHistory(), loadBoard()]);
    }
  } catch (err) { alert(err.message); }
});
$("#category-form").addEventListener("submit", async e => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.currentTarget));
  try {
    await api("/categories", {method:"POST", body:JSON.stringify(data)});
    e.currentTarget.reset(); await loadCategories(); await loadAdminDashboard(); adminMessage("Category added.");
  } catch (err) { adminMessage(err.message, true); }
});
$("#question-form").addEventListener("submit", async e => {
  e.preventDefault();
  const form = new FormData(e.currentTarget);
  const data = {
    category_id: Number(form.get("category_id")),
    question: form.get("question"),
    options: [1,2,3,4].map(i => form.get("option" + i)),
    correct_answer: Number(form.get("correct_answer")),
    difficulty: form.get("difficulty")
  };
  try {
    await api("/questions", {method:"POST", body:JSON.stringify(data)});
    e.currentTarget.reset(); await loadAdminDashboard(); adminMessage("Question added.");
  } catch (err) { adminMessage(err.message, true); }
});
$("#admin-questions").addEventListener("click", async e => {
  const button = e.target.closest("[data-archive-question]");
  if (!button || !confirm("Archive this question? It will no longer appear in new quizzes.")) return;
  try { await api(`/questions/${button.dataset.archiveQuestion}`, {method:"DELETE"}); await loadAdminDashboard(); adminMessage("Question archived or deleted."); }
  catch (err) { adminMessage(err.message, true); }
});
$("#admin-users").addEventListener("click", async e => {
  const button = e.target.closest("[data-suspend-user]");
  if (!button) return;
  try {
    const suspended = button.dataset.suspended !== "true";
    await api(`/admin/users/${button.dataset.suspendUser}`, {method:"PATCH", body:JSON.stringify({is_suspended:suspended})});
    await loadAdminDashboard(); adminMessage(suspended ? "Account suspended." : "Account restored.");
  } catch (err) { adminMessage(err.message, true); }
});
$("#admin-refresh").addEventListener("click", () => loadAdminDashboard());
$("#refresh-board").addEventListener("click", () => loadBoard().catch(err => alert(err.message)));
loadBoard().catch(() => {});
api("/auth/me").then(data => showGame(data.user)).catch(() => {});
