// Short helper for finding an element by its CSS selector.
const $ = (selector) => document.querySelector(selector);
let questions = [], current = 0, attemptId = null, signedInUser = null;

// Send requests to the Flask API and turn server errors into readable messages.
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
// Escape text before inserting it into HTML, so user content cannot become markup.
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
async function showGame(user) {
  signedInUser = user;
  $("#auth").hidden = true;
  $("#game").hidden = false;
  $("#welcome").textContent = `Signed in as ${user.username}`;
  $("#admin").hidden = user.role !== "admin";
  try {
    await Promise.all([loadCategories(), loadHistory()]);
  } catch (err) {
    $("#category-help").textContent = `Could not load quiz categories: ${err.message}. Check the server and refresh the page.`;
    $("#start").disabled = true;
  }
  if (user.role === "admin") await loadAdminDashboard();
}
async function loadCategories() {
  const data = await api("/categories");
  const categories = data.categories || [];
  const playerOptions = categories.map(c =>
    `<option value="${c.category_id}" ${c.question_count > 0 ? "" : "disabled"}>${escapeHtml(c.name)} (${c.question_count} questions)</option>`
  ).join("");
  const adminOptions = categories.map(c =>
    `<option value="${c.category_id}">${escapeHtml(c.name)}</option>`
  ).join("");

  $("#category").innerHTML = playerOptions || '<option value="">No categories available</option>';
  $("#admin-category").innerHTML = adminOptions || '<option value="">Create a category first</option>';

  const playable = categories.filter(c => c.question_count > 0);
  $("#start").disabled = playable.length === 0;
  const help = $("#category-help");
  if (!categories.length) {
    help.textContent = "No categories have been created yet. An administrator can add categories below.";
  } else if (!playable.length) {
    help.textContent = "Categories exist, but none has at least one active question with two answer choices. Ask an administrator to seed the demo questions or add questions.";
  } else {
    help.textContent = `${playable.length} category/categories ready to play.`;
    if (!playable.some(c => String(c.category_id) === $("#category").value)) {
      $("#category").value = String(playable[0].category_id);
    }
  }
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
// Load the admin-only lists together so the dashboard refreshes as one view.
async function loadAdminDashboard() {
  try {
    const [questionData, userData, attemptData, categoryData] = await Promise.all([
      api("/admin/questions"), api("/admin/users"), api("/admin/attempts"), api("/categories")
    ]);
    $("#admin-questions").innerHTML = questionData.questions.map(q => {
      const correct = q.options.findIndex(o => o.is_correct);
      return `<article class="admin-row"><div><strong>#${q.id} · ${escapeHtml(q.question)}</strong><p>${escapeHtml(q.category_name)} · ${escapeHtml(q.difficulty)} · ${q.is_active ? "Active" : "Archived"}</p><small>Correct answer: ${escapeHtml(q.options[correct]?.option || "Not set")}</small></div><div class="row-actions">${q.is_active ? `<button class="secondary" data-edit-question="${q.id}" type="button">Edit</button><button class="danger" data-archive-question="${q.id}" type="button">Archive</button>` : ""}</div></article>`;
    }).join("") || "<p>No questions have been added.</p>";
    $("#admin-categories").innerHTML = categoryData.categories.map(c => `<article class="admin-row"><div><strong>${escapeHtml(c.name)}</strong><p>${escapeHtml(c.description || "No description")}</p></div><div class="row-actions"><button class="secondary" data-edit-category="${c.category_id}" type="button">Edit</button><button class="danger" data-delete-category="${c.category_id}" type="button">Delete</button></div></article>`).join("") || "<p>No categories found.</p>";
    $("#admin-users").innerHTML = userData.users.map(u => `<article class="admin-row"><div><strong>${escapeHtml(u.username)}</strong><p>${escapeHtml(u.email)} · ${escapeHtml(u.role)}</p></div><div class="row-actions"><span class="status">${u.is_suspended ? "Suspended" : "Active"}</span>${u.user_id !== signedInUser.user_id ? `<button class="secondary" data-suspend-user="${u.user_id}" data-suspended="${u.is_suspended}" type="button">${u.is_suspended ? "Restore" : "Suspend"}</button><button class="danger" data-delete-user="${u.user_id}" type="button">Delete</button>` : "<small>Current account</small>"}</div></article>`).join("") || "<p>No accounts found.</p>";
    $("#admin-attempts").innerHTML = attemptData.attempts.map(a => `<article class="admin-row"><div><strong>Attempt #${a.attempt_id} · ${escapeHtml(a.username || "Player")}</strong><p>${escapeHtml(a.category_name || "Category")} · ${a.completed_at ? "Completed" : "In progress"}</p></div><span>${a.completed_at ? a.score + "/" + a.total_questions : "In progress"}</span></article>`).join("") || "<p>No quiz attempts yet.</p>";
    adminMessage("Dashboard refreshed.");
  } catch (err) { adminMessage(err.message, true); }
}
$("#login-form").addEventListener("submit", async e => {
  e.preventDefault();
  // Save the form element before awaiting: event.currentTarget is only reliable during event dispatch.
  const formElement = e.currentTarget;
  const data = Object.fromEntries(new FormData(formElement));
  try { const result = await api("/auth/login", {method:"POST", body:JSON.stringify(data)}); formElement.reset(); message(""); await showGame(result.user); }
  catch (err) { message(err.message); }
});
$("#register-form").addEventListener("submit", async e => {
  e.preventDefault();
  // Keep a reference to the form because the request below is asynchronous.
  const formElement = e.currentTarget;
  const data = Object.fromEntries(new FormData(formElement));
  try { const result = await api("/auth/register", {method:"POST", body:JSON.stringify(data)}); formElement.reset(); message(""); await showGame(result.user); }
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
// Display the current question and its answer choices.
function renderQuestion() {
  const q = questions[current];
  $("#progress").textContent = `QUESTION ${current + 1} OF ${questions.length}`;
  $("#question").textContent = q.question;
  $("#options").innerHTML = q.options.map(o => `<label class="option"><input type="radio" name="answer" value="${o.id}"> ${escapeHtml(o.option)}</label>`).join("");
  $("#next").textContent = current === questions.length - 1 ? "Finish quiz" : "Submit answer";
}
// Save the selected answer; the server checks it and calculates the final score.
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
  // Store the form reference before awaiting the API request.
  const formElement = e.currentTarget;
  const data = Object.fromEntries(new FormData(formElement));
  try {
    await api("/categories", {method:"POST", body:JSON.stringify(data)});
    formElement.reset(); await loadCategories(); await loadAdminDashboard(); adminMessage("Category added.");
  } catch (err) { adminMessage(err.message, true); }
});
$("#question-form").addEventListener("submit", async e => {
  e.preventDefault();
  // Keep the HTML form separately from FormData so it can be reset after the request.
  const formElement = e.currentTarget;
  const form = new FormData(formElement);
  const data = {
    category_id: Number(form.get("category_id")),
    question: form.get("question"),
    options: [1,2,3,4].map(i => form.get("option" + i)),
    correct_answer: Number(form.get("correct_answer")),
    difficulty: form.get("difficulty")
  };
  try {
    await api("/questions", {method:"POST", body:JSON.stringify(data)});
    formElement.reset(); await loadAdminDashboard(); adminMessage("Question added.");
  } catch (err) { adminMessage(err.message, true); }
});
$("#admin-questions").addEventListener("click", async e => {
  const archiveButton = e.target.closest("[data-archive-question]");
  const editButton = e.target.closest("[data-edit-question]");
  if (archiveButton) {
    if (!confirm("Archive this question? It will no longer appear in new quizzes.")) return;
    try { await api(`/questions/${archiveButton.dataset.archiveQuestion}`, {method:"DELETE"}); await loadAdminDashboard(); adminMessage("Question archived or deleted."); }
    catch (err) { adminMessage(err.message, true); }
  }
  if (editButton) {
    try {
      const data = await api("/admin/questions");
      const q = data.questions.find(item => item.id === Number(editButton.dataset.editQuestion));
      if (!q) return;
      const questionText = prompt("Edit question text:", q.question);
      if (questionText === null) return;
      const options = q.options.map((o, i) => prompt(`Edit option ${i + 1}:`, o.option));
      if (options.some(o => o === null)) return;
      const correct = q.options.findIndex(o => o.is_correct);
      const correctAnswer = prompt("Correct option number (1-" + options.length + "):", String(correct + 1));
      if (correctAnswer === null) return;
      const difficulty = prompt("Difficulty (easy, medium, hard):", q.difficulty);
      if (difficulty === null) return;
      await api(`/questions/${q.id}`, {method:"PATCH", body:JSON.stringify({category_id:q.category_id, question:questionText, options, correct_answer:Number(correctAnswer)-1, difficulty})});
      await loadAdminDashboard(); adminMessage("Question updated.");
    } catch (err) { adminMessage(err.message, true); }
  }
});
$("#admin-categories").addEventListener("click", async e => {
  const edit = e.target.closest("[data-edit-category]");
  const remove = e.target.closest("[data-delete-category]");
  if (edit) {
    const data = await api("/categories");
    const category = data.categories.find(c => c.category_id === Number(edit.dataset.editCategory));
    if (!category) return;
    const name = prompt("Category name:", category.name);
    if (name === null) return;
    const description = prompt("Description:", category.description || "");
    if (description === null) return;
    try { await api(`/categories/${category.category_id}`, {method:"PATCH", body:JSON.stringify({name,description})}); await loadCategories(); await loadAdminDashboard(); adminMessage("Category updated."); }
    catch (err) { adminMessage(err.message, true); }
  }
  if (remove) {
    if (!confirm("Delete this category? Categories used by questions or quiz attempts cannot be deleted.")) return;
    try { await api(`/categories/${remove.dataset.deleteCategory}`, {method:"DELETE"}); await loadCategories(); await loadAdminDashboard(); adminMessage("Category deleted."); }
    catch (err) { adminMessage(err.message, true); }
  }
});
$("#admin-users").addEventListener("click", async e => {
  const button = e.target.closest("[data-suspend-user]");
  const deleteButton = e.target.closest("[data-delete-user]");
  try {
    if (button) {
      const suspended = button.dataset.suspended !== "true";
      await api(`/admin/users/${button.dataset.suspendUser}`, {method:"PATCH", body:JSON.stringify({is_suspended:suspended})});
      await loadAdminDashboard(); adminMessage(suspended ? "Account suspended." : "Account restored.");
    }
    if (deleteButton) {
      if (!confirm("Permanently delete this account and its associated quiz history?")) return;
      await api(`/admin/users/${deleteButton.dataset.deleteUser}`, {method:"DELETE"});
      await loadAdminDashboard(); adminMessage("Account deleted.");
    }
  } catch (err) { adminMessage(err.message, true); }
});
$("#admin-refresh").addEventListener("click", () => loadAdminDashboard());
$("#refresh-board").addEventListener("click", () => loadBoard().catch(err => alert(err.message)));
loadBoard().catch(() => {});
api("/auth/me").then(data => showGame(data.user)).catch(() => {});
