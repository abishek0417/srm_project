let roles = {};
let result = null;
const $ = (id) => document.getElementById(id);

function showPage(name) {
  document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
  $("page-" + name).classList.add("active");
  document.querySelectorAll(".nav-link").forEach(b => b.classList.toggle("active", b.dataset.page === name));
}
document.querySelectorAll(".nav-link").forEach(b => b.addEventListener("click", () => showPage(b.dataset.page)));
document.querySelectorAll("[data-goto]").forEach(b => b.addEventListener("click", () => showPage(b.dataset.goto)));
$("go-job").addEventListener("click", () => {
  if (!$("resume").files.length) {
    $("home-error").textContent = "Please select a PDF or DOCX resume before continuing.";
    $("home-error").classList.remove("hidden");
    return;
  }
  $("home-error").classList.add("hidden");
  showPage("job");
});

$("resume").addEventListener("change", () => {
  const f = $("resume").files[0];
  $("file-name").textContent = f ? `${f.name} · ${(f.size/1024).toFixed(1)} KB` : "No file selected";
  $("home-error").classList.add("hidden");
});

async function loadRoles() {
  try {
    const response = await fetch("/api/job-roles");
    roles = await response.json();
    const select = $("job-role");
    select.innerHTML = Object.keys(roles).map(r => `<option>${r}</option>`).join("") + `<option>Custom Requirements</option>`;
    renderRequired();
  } catch (e) {
    $("job-error").textContent = "Could not load job roles. Check that the backend is running.";
    $("job-error").classList.remove("hidden");
  }
}
function renderRequired() {
  const role = $("job-role").value;
  const skills = roles[role]?.required_skills || [];
  $("required-chips").innerHTML = skills.length ? skills.map(s => `<span class="chip">${escapeHtml(s)}</span>`).join("") : `<span class="empty">Enter custom skills below.</span>`;
}
$("job-role").addEventListener("change", renderRequired);

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function fillList(id, items, emptyText) {
  $(id).innerHTML = items && items.length ? items.map(x => `<li>${escapeHtml(x)}</li>`).join("") : `<li class="empty">${emptyText}</li>`;
}
function renderProfile(data) {
  $("candidate-file").textContent = data.filename;
  fillList("education-list", data.profile.education, "No education heading detected.");
  fillList("experience-list", data.profile.experience, "No experience heading detected.");
  fillList("projects-list", data.profile.projects, "No project heading detected.");
  fillList("certifications-list", data.profile.certifications, "No certification heading detected.");
  $("profile-skills").innerHTML = data.profile.skills.length
    ? data.profile.skills.map(s => `<span class="chip">${escapeHtml(s)}</span>`).join("")
    : `<span class="empty">No skills detected.</span>`;
}
function renderResults(data) {
  const score = data.match_percentage;
  $("score").textContent = score + "%";
  $("score-ring").style.background = `conic-gradient(#26b77d ${score*3.6}deg,#e9eef4 0deg)`;
  $("score-label").textContent = score >= 75 ? "Strong skill overlap" : score >= 45 ? "Moderate skill overlap" : "More skills to develop";
  $("score-caption").textContent = `${data.job_role} · ${data.matching_skills.length} of ${data.required_skills.length} required skills detected`;
  $("candidate-match-list").innerHTML = data.profile.skills.length ? data.profile.skills.map(s => `<div class="skill-row"><span class="tick">✓</span>${escapeHtml(s)}</div>`).join("") : `<div class="empty">No skills detected</div>`;
  $("required-match-list").innerHTML = data.required_skills.map(s => {
    const ok = data.matching_skills.includes(s);
    return `<div class="skill-row ${ok ? "" : "missing"}"><span class="tick">${ok ? "✓" : "!"}</span>${escapeHtml(s)}</div>`;
  }).join("");
  $("matched-count").textContent = `${data.matching_skills.length} of ${data.required_skills.length} skills matched`;
  $("progress-fill").style.width = score + "%";
  $("summary-matching").textContent = `${data.matching_skills.length} matching`;
  $("summary-missing").textContent = `${data.missing_skills.length} not detected`;
  $("notice-text").textContent = data.notice;
}
function renderRecommendations(data) {
  $("missing-list").innerHTML = data.missing_skills.length
    ? data.missing_skills.map(s => `<div class="missing-item">⚑ &nbsp;${escapeHtml(s)}</div>`).join("")
    : `<div class="empty">No required skills are missing from the detected list.</div>`;
  $("recommendation-list").innerHTML = data.recommendations.length
    ? data.recommendations.map(r => `<div class="recommend-item"><b>${escapeHtml(r.skill)}</b><p>${escapeHtml(r.suggestion)}</p></div>`).join("")
    : `<div class="empty">Great! No additional recommendations for this role.</div>`;
}

$("analyse-btn").addEventListener("click", async () => {
  $("job-error").classList.add("hidden");
  const file = $("resume").files[0];
  if (!file) {
    $("job-error").textContent = "Please upload a resume on the Home screen first.";
    $("job-error").classList.remove("hidden");
    return;
  }
  const role = $("job-role").value;
  const form = new FormData();
  form.append("resume", file);
  form.append("job_role", role);
  form.append("custom_skills", $("custom-skills").value);
  const btn = $("analyse-btn");
  btn.disabled = true;
  btn.textContent = "Analysing resume...";
  try {
    const response = await fetch("/api/analyse", {method:"POST", body:form});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Analysis failed.");
    result = data;
    renderProfile(data);
    renderResults(data);
    renderRecommendations(data);
    showPage("profile");
  } catch (error) {
    $("job-error").textContent = error.message;
    $("job-error").classList.remove("hidden");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "⌕ &nbsp; Analyse Resume";
  }
});

loadRoles();
