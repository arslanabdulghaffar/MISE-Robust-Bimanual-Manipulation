"use strict";

// Deliberately no localStorage/sessionStorage, analytics, third-party code, or AI.
// Only authenticated server-confirmed writes may display a Saved indication.
(() => {
  const $ = (id) => document.getElementById(id);
  const fields = ["category", "cue", "target_visibility", "rationale"];
  const expectedChoices = {
    category: ["CURRENT_IMAGE_OBSERVABLE", "TEMPORAL_HISTORY_DEPENDENT", "PRIVILEGED_NOT_VISUALLY_OBSERVABLE", "OBSERVABILITY_UNDETERMINED"],
    cue: ["present", "absent", "uncertain"],
    target_visibility: ["visible", "partial", "occluded", "uncertain"],
  };
  let state = null;
  let csrf = null;
  let selectedRole = null;
  let currentIndex = 0;
  let dirty = false;
  let busy = false;
  let stale = false;
  let generation = 0;
  let zoom = 1;
  let panX = 0;
  let panY = 0;
  let dragging = null;
  let imageReady = false;
  let privacyTimer = null;
  let privacyDeadline = 0;
  const PRIVACY_IDLE_MS = 30 * 60 * 1000;
  let channel = null;
  try { channel = new BroadcastChannel("mise-annotation-session"); } catch (_) { /* Server authorization remains authoritative. */ }
  // The official wording is always visible. Start only its secondary explanation
  // collapsed on desktop; narrow screens retain the original expanded note.
  if (window.matchMedia("(min-width: 801px)").matches) document.querySelector(".secondary-note").open = false;

  class ApiError extends Error {
    constructor(message, status) { super(message); this.status = status; }
  }

  async function api(path, body) {
    const requestGeneration = generation;
    const headers = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (csrf && body !== undefined && path !== "/api/login") headers["X-CSRF-Token"] = csrf;
    let response;
    try {
      response = await fetch(path, {
        method: body === undefined ? "GET" : "POST", headers,
        credentials: "same-origin", cache: "no-store", redirect: "error",
        ...(body === undefined ? {} : { body: JSON.stringify(body) }),
      });
    } catch (_) { throw new ApiError("Cannot reach the local server. Your unsaved entry is still on this screen. Please retry before leaving.", 0); }
    let data;
    try { data = await response.json(); }
    catch (_) { throw new ApiError("The server returned an unreadable response. No save is confirmed.", response.status); }
    if (!response.ok) throw new ApiError(data.error || "The request could not be completed. No save is confirmed.", response.status);
    // No heartbeat: local privacy expiry follows successful authenticated server
    // activity, not keystrokes. Anonymous session checks never extend the timer.
    const authenticatedActivity = (path === "/api/session" || path === "/api/login")
      ? data.authenticated === true
      : ["/api/state", "/api/save", "/api/finish"].includes(path) && state !== null;
    if (requestGeneration === generation && authenticatedActivity) armPrivacyTimer();
    return data;
  }

  function armPrivacyTimer() {
    if (privacyTimer !== null) window.clearTimeout(privacyTimer);
    privacyDeadline = Date.now() + PRIVACY_IDLE_MS;
    privacyTimer = window.setTimeout(expirePrivateView, PRIVACY_IDLE_MS);
  }

  function expirePrivateView() {
    if (!privacyDeadline || Date.now() < privacyDeadline) return;
    // Retain only the request token long enough to invalidate the server session;
    // all answers and identifying DOM contents disappear synchronously first.
    const logoutToken = csrf;
    welcome("For privacy, the inactive session has been cleared. Your saved work is retained; unsaved edits were not saved. Sign in with your own credentials to continue. A session login is not independent proof of who performed the annotation.");
    announceSessionChange();
    if (logoutToken) {
      fetch("/api/logout", {
        method: "POST", credentials: "same-origin", cache: "no-store", redirect: "error",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": logoutToken },
        body: "{}",
      }).catch(() => { /* Local privacy clearing does not depend on network success. */ });
    }
  }

  function screen(name) {
    for (const key of ["loading", "welcome", "annotation", "complete"]) $(`${key}-screen`).hidden = key !== name;
  }

  function clearSensitive() {
    if (privacyTimer !== null) window.clearTimeout(privacyTimer);
    privacyTimer = null;
    privacyDeadline = 0;
    generation += 1;
    state = null; csrf = null; selectedRole = null;
    dirty = false; busy = false; stale = false; currentIndex = 0;
    for (const field of fields) { $(field).value = ""; $(field).disabled = false; $(field).removeAttribute("aria-invalid"); $(`${field}-error`).textContent = ""; $(`${field}-error`).hidden = true; }
    for (const id of ["category", "cue", "target_visibility"]) $(id).replaceChildren();
    for (const id of ["role-badge", "item-title", "progress-count", "remaining-count", "boundary-definition", "boundary-note", "rubric-instructions", "save-status", "finish-help", "image-navigator", "receipt-role", "receipt-file", "receipt-sha", "confirm-rater-id", "workspace-error-text", "complete-error", "finish-error"]) $(id).textContent = "";
    $("password").value = "";
    $("independence-confirm").checked = false;
    $("independence-confirm").disabled = false;
    $("cancel-finish").disabled = false;
    $("confirm-finish").disabled = true;
    imageReady = false;
    $("current-image").removeAttribute("src");
    $("current-image").hidden = true;
    $("current-image").onload = null;
    $("current-image").onerror = null;
    $("session-controls").hidden = true;
    $("login-form").hidden = true;
    $("workspace-error").hidden = true;
    $("complete-error").hidden = true;
    $("finish-error").hidden = true;
    $("login-error").textContent = "";
    $("login-error").hidden = true;
    $("progress-fill").style.width = "0%";
    $("progress-track").setAttribute("aria-valuenow", "0");
    $("annotation-guide").open = false;
    $("navigator-details").open = false;
    if ($("finish-dialog").open) $("finish-dialog").close();
    document.title = "MISE Experiment D — Human Observability Annotation";
    window.name = "";
    for (const card of document.querySelectorAll(".role-card")) card.setAttribute("aria-pressed", "false");
    resetZoom();
  }

  function welcome(message = "") {
    clearSensitive();
    screen("welcome");
    $("welcome-message").textContent = message;
    $("welcome-message").hidden = !message;
    $("login-submit").disabled = false;
  }

  function announceSessionChange() { if (channel) channel.postMessage({ type: "session-changed" }); }
  if (channel) channel.onmessage = (event) => {
    if (event.data && event.data.type === "session-changed") welcome("The session changed in another tab. Sign in again with your own assigned credentials.");
  };

  function isComplete(row) {
    return expectedChoices.category.includes(row.category) && expectedChoices.cue.includes(row.cue)
      && expectedChoices.target_visibility.includes(row.target_visibility)
      && typeof row.rationale === "string" && row.rationale.trim().length > 0;
  }

  function validateState(next) {
    if (!next || !["A", "B"].includes(next.role) || next.total !== 200 || !Array.isArray(next.records) || next.records.length !== 200 || !next.rubric) throw new Error("Unexpected assignment format. Stop and contact the project lead.");
    for (const [field, expected] of Object.entries(expectedChoices)) {
      const values = next.rubric[field === "category" ? "categories" : field];
      if (JSON.stringify(values) !== JSON.stringify(expected)) throw new Error("The supplied rubric differs from the frozen choices. Stop and contact the project lead.");
    }
    const ids = new Set();
    for (const row of next.records) {
      if (typeof row.opaque_id !== "string" || ids.has(row.opaque_id) || typeof row.boundary_definition !== "string") throw new Error("The assignment IDs or boundary instructions are invalid. Stop and contact the project lead.");
      ids.add(row.opaque_id);
    }
    if (next.completed && (!next.receipt || next.receipt.status !== "COMPLETE" || next.receipt.validator_status !== "PASS" || typeof next.receipt.sha256 !== "string" || !/^[a-f0-9]{64}$/.test(next.receipt.sha256))) throw new Error("A valid completion receipt was not supplied. Stop and contact the project lead.");
    return next;
  }

  function initializeSession(session) {
    if (!session.authenticated) { welcome(); return; }
    state = validateState(session.state);
    csrf = session.csrf_token;
    if (typeof csrf !== "string" || !csrf) throw new Error("The session could not be verified. Please sign in again.");
    $("session-controls").hidden = false;
    $("role-badge").textContent = `Annotator ${state.role}`;
    $("password").value = "";
    $("login-form").hidden = true;
    $("rubric-instructions").textContent = state.rubric.instructions;
    for (const [field] of Object.entries(expectedChoices)) {
      $(field).replaceChildren(new Option("Select an answer…", ""));
      for (const value of state.rubric[field === "category" ? "categories" : field]) $(field).add(new Option(value, value));
    }
    const first = state.records.findIndex((row) => !isComplete(row));
    currentIndex = first < 0 ? 0 : first;
    if (state.completed) renderCompletion();
    else { screen("annotation"); renderRecord(); }
  }

  async function restoreSession() {
    clearSensitive();
    screen("loading");
    const run = generation;
    try {
      const session = await api("/api/session");
      if (run !== generation) return;
      initializeSession(session);
    } catch (error) { if (run === generation) welcome(error.message); }
  }

  function clearErrors() {
    $("workspace-error").hidden = true;
    for (const field of fields) { $(field).removeAttribute("aria-invalid"); $(`${field}-error`).hidden = true; $(`${field}-error`).textContent = ""; }
  }

  function handleError(error) {
    if (error.status === 401 || error.status === 403) { announceSessionChange(); welcome("Your session has ended or changed. Sign in again to restore your saved draft. Unsaved edits were not saved."); return; }
    if (error.status === 409) stale = true;
    $("workspace-error-text").textContent = error.status === 409
      ? "This draft changed in another session or was already completed. Your edits have not overwritten it. Reload the saved draft to continue. Unsaved edits on this screen will be discarded only after confirmation."
      : error.message;
    $("workspace-error").hidden = false;
    $("reload-draft").hidden = !stale;
    savedStatus("Not saved — please resolve the error before leaving.", "error");
    updateButtons();
  }

  function savedStatus(text, status) { $("save-status").textContent = text; $("save-status").dataset.status = status; }
  function updateButtons() {
    const locked = busy || stale || !state || state.completed;
    for (const id of ["save-next", "save-draft", "first-unanswered"]) $(id).disabled = locked;
    $("save-next").disabled = locked || !imageReady;
    $("previous").disabled = locked || currentIndex === 0;
    $("logout").disabled = busy;
    $("complete-logout").disabled = busy;
    for (const field of fields) $(field).disabled = locked;
    for (const button of $("image-navigator").querySelectorAll("button")) button.disabled = locked;
    $("finish").disabled = locked || dirty || state.answered_count !== state.total;
    $("finish-help").textContent = state && state.answered_count === state.total
      ? (dirty ? "Save your latest changes before finishing." : "All responses saved. Review, then confirm independence.")
      : "Finish becomes available after all 200 responses are complete and saved.";
  }

  function updateProgress() {
    $("progress-count").textContent = `Annotated: ${state.answered_count} / ${state.total}`;
    const percent = Math.round(state.answered_count / state.total * 100);
    $("remaining-count").textContent = `Remaining: ${state.total - state.answered_count} · ${percent}%`;
    $("progress-track").setAttribute("aria-valuenow", String(percent));
    $("progress-track").setAttribute("aria-valuetext", `${state.answered_count} of ${state.total} complete, ${percent}%`);
    $("progress-fill").style.width = `${percent}%`;
    $("image-navigator").replaceChildren();
    state.records.forEach((row, index) => {
      const complete = isComplete(row);
      const partial = fields.some((field) => row[field] !== null && row[field] !== undefined && row[field] !== "");
      const button = document.createElement("button");
      button.type = "button";
      button.className = `nav-item${complete ? " answered" : partial ? " partial" : ""}`;
      button.textContent = String(index + 1);
      button.setAttribute("aria-label", `Image ${index + 1}, ${complete ? "complete" : partial ? "partial draft" : "unanswered"}`);
      if (index === currentIndex) button.setAttribute("aria-current", "true");
      button.addEventListener("click", () => navigate(index));
      $("image-navigator").append(button);
    });
  }

  function renderRecord() {
    if (!state || state.completed) return;
    const row = state.records[currentIndex];
    dirty = false;
    clearErrors();
    $("item-title").textContent = `Image ${currentIndex + 1} of ${state.total}`;
    $("boundary-definition").textContent = row.boundary_definition;
    $("boundary-note").textContent = row.boundary_definition.startsWith("Before spoon retrieval:")
      ? "Look at the current drawer/source configuration. Decide which relevant condition can be assessed from this one image. Do not infer earlier history or hidden contact/force state."
      : row.boundary_definition.startsWith("Before spoon placement:")
        ? "Look at the spoon and receiving gripper. Decide whether there is a concrete visible retention cue, or whether earlier history or hidden physical information would be required."
        : "Use the exact official boundary definition above. Do not infer earlier history or hidden physical information.";
    for (const field of fields) $(field).value = row[field] ?? "";
    const hasDraft = fields.some((field) => row[field] !== null && row[field] !== undefined && row[field] !== "");
    savedStatus(hasDraft ? "Saved draft restored from this computer." : "Unanswered — no response selected.", hasDraft ? "saved" : "empty");
    resetZoom();
    imageReady = false;
    $("current-image").hidden = true;
    $("image-status").hidden = false;
    $("image-status").textContent = "Loading image…";
    const imageGeneration = generation;
    const opaque = row.opaque_id;
    $("current-image").onload = () => {
      if (generation !== imageGeneration || !state || state.records[currentIndex].opaque_id !== opaque) return;
      $("current-image").hidden = false;
      $("image-status").hidden = true;
      imageReady = true;
      updateButtons();
    };
    $("current-image").onerror = () => {
      if (generation !== imageGeneration || !state) return;
      $("image-status").textContent = "Image could not be loaded. Do not annotate an unavailable image. Check the local server and reload your saved draft.";
      $("image-status").hidden = false;
      imageReady = false;
      updateButtons();
    };
    $("current-image").src = `/api/images/${encodeURIComponent(opaque)}`;
    updateProgress();
    updateButtons();
  }

  function enteredFields() {
    const value = {};
    for (const field of fields) value[field] = $(field).value === "" ? null : $(field).value;
    return value;
  }

  function validCurrent() {
    clearErrors();
    if (!imageReady) { savedStatus("Wait for the supplied image to load before completing this item.", "error"); return false; }
    let firstInvalid = null;
    const messages = { category: "Choose a category. No category is selected by default.", cue: "Choose present, absent, or uncertain.", target_visibility: "Choose the target visibility.", rationale: "Write a nonempty rationale in your own words." };
    for (const field of fields) {
      const value = $(field).value;
      const valid = field === "rationale" ? Boolean(value.trim()) : expectedChoices[field].includes(value);
      if (!valid) {
        $(field).setAttribute("aria-invalid", "true");
        $(`${field}-error`).textContent = messages[field];
        $(`${field}-error`).hidden = false;
        firstInvalid ||= $(field);
      }
    }
    if (firstInvalid) { firstInvalid.focus(); savedStatus("Complete the highlighted fields before Save & Next.", "error"); return false; }
    return true;
  }

  async function saveCurrent(complete = false) {
    if (!state || state.completed || busy || stale) return false;
    if (complete && !validCurrent()) return false;
    if (!dirty && !complete) return true;
    const run = generation;
    const index = currentIndex;
    const request = { opaque_id: state.records[index].opaque_id, fields: enteredFields(), revision: state.revision, complete };
    busy = true; updateButtons();
    savedStatus("Saving to this computer…", "saving");
    try {
      const next = await api("/api/save", request);
      if (run !== generation) return false;
      state = validateState(next);
      dirty = false;
      savedStatus("Saved — confirmed by the local server.", "saved");
      clearErrors();
      updateProgress();
      return true;
    } catch (error) { if (run === generation) handleError(error); return false; }
    finally { if (run === generation) { busy = false; updateButtons(); } }
  }

  async function navigate(index) {
    if (!state || busy || stale || index === currentIndex || index < 0 || index >= state.total) return;
    if (!(await saveCurrent(false))) return;
    currentIndex = index;
    renderRecord();
    $("item-title").scrollIntoView({ block: "nearest" });
  }

  function renderCompletion() {
    dirty = false;
    if ($("finish-dialog").open) $("finish-dialog").close();
    screen("complete");
    for (const field of fields) $(field).value = "";
    $("current-image").removeAttribute("src");
    $("image-navigator").replaceChildren();
    const receipt = state.receipt || {};
    $("receipt-role").textContent = `Annotator ${state.role}`;
    $("receipt-file").textContent = receipt.filename || receipt.completed_response_path || receipt.response_path || `annotator_${state.role}/completed-response.json`;
    $("receipt-sha").textContent = receipt.sha256 || receipt.completed_response_sha256 || receipt.response_sha256 || "See the saved local receipt.";
    $("complete-error").hidden = true;
    $("confirm-rater-id").textContent = "";
    $("independence-confirm").checked = false;
    $("logout").disabled = false;
    $("complete-logout").disabled = false;
    window.scrollTo(0, 0);
  }

  async function logout() {
    if (busy) return;
    if (state && !state.completed && dirty && !(await saveCurrent(false))) {
      if (!state || !window.confirm("Your latest changes could not be saved. Sign out anyway and discard only these unsaved edits? Your previously saved draft will be retained.")) return;
    }
    const run = generation;
    busy = true; updateButtons();
    try {
      await api("/api/logout", {});
      if (run !== generation) return;
      announceSessionChange();
      welcome("Signed out. Your saved work remains private. The next annotator can choose their own role and credentials.");
    } catch (error) {
      if (run !== generation) return;
      if (error.status === 401 || error.status === 403) { announceSessionChange(); welcome("The session has ended or changed. Saved work remains private."); return; }
      if (state && state.completed) { $("complete-error").textContent = `Sign-out was not confirmed. ${error.message}`; $("complete-error").hidden = false; }
      else handleError(error);
    } finally { if (run === generation) { busy = false; updateButtons(); } }
  }

  function resetZoom() { zoom = 1; panX = 0; panY = 0; dragging = null; applyZoom(); }
  function applyZoom() {
    $("current-image").style.transform = `translate(${panX}px, ${panY}px) scale(${zoom})`;
    $("zoom-value").textContent = `${Math.round(zoom * 100)}%`;
    $("image-viewport").classList.toggle("zoomed", zoom > 1);
    $("image-viewport").classList.remove("dragging");
    $("zoom-out").disabled = zoom <= 1;
    $("zoom-in").disabled = zoom >= 4;
  }
  $("zoom-in").addEventListener("click", () => { zoom = Math.min(4, zoom + .25); applyZoom(); });
  $("zoom-out").addEventListener("click", () => { zoom = Math.max(1, zoom - .25); if (zoom === 1) { panX = 0; panY = 0; } applyZoom(); });
  $("zoom-reset").addEventListener("click", resetZoom);
  $("image-viewport").addEventListener("pointerdown", (event) => {
    if (zoom <= 1) return;
    dragging = { x: event.clientX - panX, y: event.clientY - panY };
    $("image-viewport").setPointerCapture(event.pointerId);
    $("image-viewport").classList.add("dragging");
  });
  $("image-viewport").addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const bounds = $("image-viewport").getBoundingClientRect();
    panX = Math.max(-bounds.width * (zoom - 1) / 2, Math.min(bounds.width * (zoom - 1) / 2, event.clientX - dragging.x));
    panY = Math.max(-bounds.height * (zoom - 1) / 2, Math.min(bounds.height * (zoom - 1) / 2, event.clientY - dragging.y));
    applyZoom();
    $("image-viewport").classList.add("dragging");
  });
  for (const event of ["pointerup", "pointercancel"]) $("image-viewport").addEventListener(event, () => { dragging = null; $("image-viewport").classList.remove("dragging"); });

  for (const card of document.querySelectorAll(".role-card")) card.addEventListener("click", () => {
    selectedRole = card.dataset.role;
    for (const other of document.querySelectorAll(".role-card")) other.setAttribute("aria-pressed", String(other === card));
    $("login-title").textContent = `Sign in as Annotator ${selectedRole}`;
    $("login-form").hidden = false;
    $("login-error").hidden = true;
    $("password").value = "";
    $("password").focus();
  });
  $("cancel-login").addEventListener("click", () => welcome());
  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!selectedRole || busy) return;
    const run = generation;
    busy = true;
    $("login-submit").disabled = true;
    $("login-error").hidden = true;
    try {
      const session = await api("/api/login", { role: selectedRole, password: $("password").value });
      $("password").value = "";
      if (run !== generation) return;
      initializeSession(session);
      announceSessionChange();
      window.scrollTo(0, 0);
    } catch (error) {
      if (run !== generation) return;
      $("password").value = "";
      $("login-error").textContent = error.message;
      $("login-error").hidden = false;
      $("password").focus();
    } finally { if (run === generation) { busy = false; $("login-submit").disabled = false; updateButtons(); } }
  });

  for (const field of fields) $(field).addEventListener("input", () => {
    if (!state || busy || state.completed) return;
    dirty = true;
    $(field).removeAttribute("aria-invalid");
    $(`${field}-error`).hidden = true;
    savedStatus("Unsaved changes — save before leaving.", "unsaved");
    updateButtons();
  });
  $("annotation-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!(await saveCurrent(true))) return;
    if (currentIndex + 1 < state.total) { currentIndex += 1; renderRecord(); }
    else if (state.answered_count < state.total) { currentIndex = state.records.findIndex((row) => !isComplete(row)); renderRecord(); }
    else { savedStatus("All 200 responses saved. Review your work, then choose Finish Annotation.", "saved"); $("finish").focus(); }
  });
  $("save-draft").addEventListener("click", async () => { const changed = dirty; if (await saveCurrent(false) && !changed) savedStatus("No changes to save.", "empty"); });
  $("previous").addEventListener("click", () => navigate(currentIndex - 1));
  $("first-unanswered").addEventListener("click", async () => {
    if (!state || !(await saveCurrent(false))) return;
    const index = state.records.findIndex((row) => !isComplete(row));
    if (index >= 0) { currentIndex = index; renderRecord(); }
    else savedStatus("All responses are complete and saved. You can review or finish.", "saved");
  });
  $("reload-draft").addEventListener("click", () => {
    if (dirty && !window.confirm("Reload the server’s saved draft? Unsaved edits on this screen will be discarded.")) return;
    restoreSession();
  });
  $("finish").addEventListener("click", () => {
    if (!state || state.completed || busy || dirty || stale || state.answered_count !== state.total) return;
    $("confirm-rater-id").textContent = state.rater_id;
    $("independence-confirm").checked = false;
    $("confirm-finish").disabled = true;
    $("finish-error").hidden = true;
    $("finish-dialog").showModal();
  });
  $("independence-confirm").addEventListener("change", () => { $("confirm-finish").disabled = !$("independence-confirm").checked; });
  $("cancel-finish").addEventListener("click", () => { if (!busy) $("finish-dialog").close(); });
  $("finish-dialog").addEventListener("cancel", (event) => { if (busy) event.preventDefault(); });
  $("finish-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state || busy || !$("independence-confirm").checked) return;
    const run = generation;
    busy = true;
    $("confirm-finish").disabled = true;
    $("cancel-finish").disabled = true;
    $("independence-confirm").disabled = true;
    try {
      const next = await api("/api/finish", { revision: state.revision, rater_id: state.rater_id, independent_blinded: true });
      if (run !== generation) return;
      state = validateState(next);
      if (!state.completed) throw new Error("Completion was not confirmed by the server. Do not treat this submission as finished.");
      renderCompletion();
    } catch (error) {
      if (run !== generation) return;
      if (error.status === 401 || error.status === 403) { handleError(error); return; }
      if (error.status === 409) { $("finish-dialog").close(); handleError(error); }
      else { $("finish-error").textContent = error.message; $("finish-error").hidden = false; }
    } finally {
      if (run === generation) { busy = false; $("confirm-finish").disabled = !$("independence-confirm").checked; $("cancel-finish").disabled = false; $("independence-confirm").disabled = false; updateButtons(); }
    }
  });
  $("logout").addEventListener("click", logout);
  $("complete-logout").addEventListener("click", logout);
  document.querySelector(".brand").addEventListener("click", async (event) => {
    event.preventDefault();
    if (busy) return;
    if (state && !state.completed && !(await saveCurrent(false))) return;
    restoreSession();
  });

  // Clear immediately before a browser back/forward-cache snapshot, and require
  // server reauthentication on pageshow. No response survives ordinary Back.
  window.addEventListener("pagehide", () => { clearSensitive(); screen("loading"); });
  window.addEventListener("pageshow", () => restoreSession());
  // Browsers may throttle background timers. Clear an expired view before it is
  // used again, without requesting a heartbeat that would prolong the session.
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") expirePrivateView(); });
  window.addEventListener("focus", expirePrivateView);
  window.addEventListener("beforeunload", (event) => {
    if (dirty || busy) { event.preventDefault(); event.returnValue = ""; }
  });
})();
