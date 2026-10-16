"use strict";

// Answers remain in memory and on the authenticated server only. No browser
// storage, third-party requests, generated answers, or background heartbeats.
(() => {
  const $ = (id) => document.getElementById(id);
  const fields = ["category", "cue", "target_visibility", "rationale"];
  const choices = {
    category: ["CURRENT_IMAGE_OBSERVABLE", "TEMPORAL_HISTORY_DEPENDENT", "PRIVILEGED_NOT_VISUALLY_OBSERVABLE", "OBSERVABILITY_UNDETERMINED"],
    cue: ["present", "absent", "uncertain"],
    target_visibility: ["visible", "partial", "occluded", "uncertain"],
  };
  const attestations = ["independent", "third", "original", "materials"];
  const IDLE_MS = 30 * 60 * 1000;
  const AUTOSAVE_MS = 700;
  let state = null, csrf = null, enrollmentToken = null;
  let generation = 0, currentIndex = 0, editVersion = 0;
  let dirty = false, busy = false, stale = false, imageReady = false;
  let savePromise = null, saveTimer = null, privacyTimer = null, privacyDeadline = 0;
  let zoom = 1, panX = 0, panY = 0, dragging = null;
  let channel = null;
  try { channel = new BroadcastChannel("mise-adjudication-session"); } catch (_) { /* Server checks remain authoritative. */ }

  class ApiError extends Error {
    constructor(message, status) { super(message); this.status = status; }
  }

  async function api(path, body) {
    const run = generation;
    const headers = { Accept: "application/json" };
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      const token = path === "/api/enroll" ? enrollmentToken : csrf;
      if (token && path !== "/api/login") headers["X-CSRF-Token"] = token;
    }
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(path, {
        method: body === undefined ? "GET" : "POST", headers,
        credentials: "same-origin", cache: "no-store", redirect: "error", signal: controller.signal,
        ...(body === undefined ? {} : { body: JSON.stringify(body) }),
      });
      let data;
      try { data = await response.json(); }
      catch (_) { throw new ApiError("The server response was unreadable. No save is confirmed; reload the saved draft before retrying if a write was in progress.", response.status); }
      if (!response.ok) throw new ApiError(typeof data.error === "string" ? data.error : "The request could not be completed. No save is confirmed.", response.status);
      const authenticated = ["/api/session", "/api/login", "/api/enroll"].includes(path)
        ? data.authenticated === true : ["/api/state", "/api/save", "/api/finish"].includes(path) && state !== null;
      if (run === generation && authenticated) armPrivacyTimer();
      return data;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      throw new ApiError("The server could not confirm this request. Your unsaved edits remain on this screen. Check the connection; reload the saved draft if the last write may have reached the server.", 0);
    } finally { window.clearTimeout(timeout); }
  }

  function screen(name) {
    for (const key of ["loading", "welcome", "annotation", "complete"]) $(`${key}-screen`).hidden = key !== name;
  }
  function cancelAutosave() {
    if (saveTimer !== null) window.clearTimeout(saveTimer);
    saveTimer = null;
  }
  function armPrivacyTimer() {
    if (privacyTimer !== null) window.clearTimeout(privacyTimer);
    privacyDeadline = Date.now() + IDLE_MS;
    privacyTimer = window.setTimeout(expirePrivateView, IDLE_MS);
  }
  function expirePrivateView() {
    if (!privacyDeadline || Date.now() < privacyDeadline) return;
    const token = csrf;
    welcome({ enrollment_required: false }, "The inactive view has been cleared for privacy. Sign in to restore saved work. Unsaved edits were not confirmed saved.");
    announceSessionChange();
    if (token) fetch("/api/logout", {
      method: "POST", credentials: "same-origin", cache: "no-store", redirect: "error",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": token }, body: "{}",
    }).catch(() => { /* Privacy clearing does not wait for the server. */ });
  }
  function clearSensitive() {
    cancelAutosave();
    if (privacyTimer !== null) window.clearTimeout(privacyTimer);
    privacyTimer = null; privacyDeadline = 0; generation += 1;
    state = null; csrf = null; enrollmentToken = null; savePromise = null;
    dirty = false; busy = false; stale = false; imageReady = false; currentIndex = 0; editVersion = 0;
    for (const field of fields) {
      $(field).value = ""; $(field).disabled = false; $(field).removeAttribute("aria-invalid");
      $(`${field}-error`).textContent = ""; $(`${field}-error`).hidden = true;
    }
    for (const field of Object.keys(choices)) $(field).replaceChildren();
    for (const id of ["item-title", "progress-count", "remaining-count", "boundary-definition", "rubric-instructions", "save-status", "finish-help", "image-navigator", "receipt-rater", "receipt-sha", "confirm-rater-id", "workspace-error-text", "complete-error", "finish-error", "enroll-error", "login-error"]) $(id).textContent = "";
    for (const id of ["rater-id", "enroll-password", "confirm-password", "password"]) $(id).value = "";
    for (const prefix of ["enroll", "finish"]) for (const suffix of attestations) { $(`${prefix}-${suffix}`).checked = false; $(`${prefix}-${suffix}`).disabled = false; }
    for (const id of ["login-form", "enroll-form", "session-controls", "workspace-error", "complete-error", "finish-error", "enroll-error", "login-error", "retry-connection"]) $(id).hidden = true;
    $("confirm-finish").disabled = true; $("cancel-finish").disabled = false;
    $("current-image").onload = null; $("current-image").onerror = null;
    $("current-image").removeAttribute("src"); $("current-image").hidden = true;
    $("progress-fill").style.width = "0%"; $("progress-track").setAttribute("aria-valuenow", "0");
    $("annotation-guide").open = false; $("navigator-details").open = false;
    if ($("finish-dialog").open) $("finish-dialog").close();
    window.name = ""; resetZoom();
  }
  function welcome(session = {}, message = "") {
    clearSensitive(); screen("welcome");
    enrollmentToken = typeof session.enrollment_csrf_token === "string" ? session.enrollment_csrf_token : null;
    $("enroll-form").hidden = !(session.enrollment_required && enrollmentToken);
    $("login-form").hidden = Boolean(session.enrollment_required) || session.connection_failed === true;
    $("welcome-message").textContent = message; $("welcome-message").hidden = !message;
    $("retry-connection").hidden = !session.connection_failed;
    $("enroll-submit").disabled = false; $("login-submit").disabled = false;
  }
  function announceSessionChange() { if (channel) channel.postMessage({ type: "session-changed" }); }
  if (channel) channel.onmessage = (event) => {
    if (event.data && event.data.type === "session-changed") welcome({ enrollment_required: false }, "The session changed in another tab. Sign in again to continue your saved review.");
  };

  function isComplete(row) {
    return choices.category.includes(row.category) && choices.cue.includes(row.cue)
      && choices.target_visibility.includes(row.target_visibility)
      && typeof row.rationale === "string" && Boolean(row.rationale.trim()) && row.rationale.length <= 4000;
  }
  function validateState(next) {
    if (!next || next.total !== 32 || !Array.isArray(next.records) || next.records.length !== 32
        || !Number.isInteger(next.revision) || next.revision < 0 || typeof next.rater_id !== "string" || !next.rater_id.trim()
        || !next.rubric || typeof next.rubric.instructions !== "string") throw new Error("The review assignment is invalid. Stop and contact the project lead.");
    for (const [field, values] of Object.entries(choices)) {
      if (JSON.stringify(next.rubric[field === "category" ? "categories" : field]) !== JSON.stringify(values)) throw new Error("The supplied rubric does not match the frozen choices. Stop and contact the project lead.");
    }
    const ids = new Set();
    for (const row of next.records) {
      if (typeof row.opaque_id !== "string" || !row.opaque_id || ids.has(row.opaque_id) || typeof row.boundary_definition !== "string") throw new Error("The image identifiers or official instructions are invalid. Stop and contact the project lead.");
      ids.add(row.opaque_id);
      for (const field of Object.keys(choices)) if (row[field] !== null && !choices[field].includes(row[field])) throw new Error("A saved choice is invalid. Stop and contact the project lead.");
      if (typeof row.rationale !== "string" || row.rationale.length > 4000) throw new Error("A saved rationale is invalid. Stop and contact the project lead.");
    }
    if (next.answered_count !== next.records.filter(isComplete).length) throw new Error("The saved progress could not be verified. Reload your saved draft.");
    if (next.completed && (!next.receipt || next.receipt.status !== "COMPLETE" || next.receipt.validator_status !== "PASS"
        || !/^[a-f0-9]{64}$/.test(next.receipt.sha256 || "") || next.answered_count !== 32)) throw new Error("A valid completion receipt was not supplied. Completion is not confirmed.");
    return next;
  }
  function initializeSession(session) {
    if (!session.authenticated) { welcome(session); return; }
    const next = validateState(session.state);
    if (typeof session.csrf_token !== "string" || !session.csrf_token) throw new Error("The private session could not be verified. Sign in again.");
    state = next; csrf = session.csrf_token; enrollmentToken = null;
    $("session-controls").hidden = false; $("login-form").hidden = true; $("enroll-form").hidden = true;
    for (const id of ["password", "enroll-password", "confirm-password", "rater-id"]) $(id).value = "";
    $("rubric-instructions").textContent = state.rubric.instructions;
    for (const field of Object.keys(choices)) {
      $(field).replaceChildren(new Option("Select an answer…", ""));
      for (const value of state.rubric[field === "category" ? "categories" : field]) $(field).add(new Option(value, value));
    }
    const first = state.records.findIndex((row) => !isComplete(row));
    currentIndex = first < 0 ? 0 : first;
    if (state.completed) renderCompletion(); else { screen("annotation"); renderRecord(); }
  }
  async function restoreSession() {
    clearSensitive(); screen("loading"); const run = generation;
    try { const session = await api("/api/session"); if (run === generation) initializeSession(session); }
    catch (error) { if (run === generation) welcome({ connection_failed: true }, error.message); }
  }
  function clearErrors() {
    $("workspace-error").hidden = true;
    for (const field of fields) { $(field).removeAttribute("aria-invalid"); $(`${field}-error`).hidden = true; $(`${field}-error`).textContent = ""; }
  }
  function savedStatus(text, status) { $("save-status").textContent = text; $("save-status").dataset.status = status; }
  function handleError(error) {
    if (error.status === 401 || error.status === 403) {
      announceSessionChange(); welcome({ enrollment_required: false }, "Your session ended or changed. Sign in to restore saved work. Unsaved changes were not confirmed saved."); return;
    }
    if (error.status === 409) { stale = true; cancelAutosave(); }
    $("workspace-error-text").textContent = error.status === 409
      ? "The saved draft changed or was completed elsewhere. Your edits have not overwritten it. Reload the saved draft to continue; you will be asked before discarding unsaved edits."
      : error.message;
    $("workspace-error").hidden = false; $("reload-draft").hidden = false;
    savedStatus("Save not confirmed. Resolve the error before leaving.", "error"); updateButtons();
  }
  function updateButtons() {
    const locked = busy || stale || !state || state.completed;
    for (const id of ["save-next", "save-draft", "first-unanswered"]) $(id).disabled = locked;
    $("save-next").disabled = locked || !imageReady;
    $("previous").disabled = locked || currentIndex === 0;
    $("logout").disabled = busy; $("complete-logout").disabled = busy;
    for (const field of fields) $(field).disabled = locked || !imageReady;
    for (const button of $("image-navigator").querySelectorAll("button")) button.disabled = locked;
    $("finish").disabled = locked || dirty || savePromise !== null || state?.answered_count !== state?.total;
    $("finish-help").textContent = state?.answered_count === state?.total && state
      ? dirty || savePromise ? "Wait for your latest changes to be saved." : "All responses saved. Review, then finish."
      : "Finish becomes available after all 32 responses are complete and saved.";
  }
  function updateProgress() {
    $("progress-count").textContent = `Saved complete: ${state.answered_count} / ${state.total}`;
    const percent = Math.round(state.answered_count / state.total * 100);
    $("remaining-count").textContent = `Remaining: ${state.total - state.answered_count} · ${percent}%`;
    $("progress-track").setAttribute("aria-valuenow", String(percent));
    $("progress-track").setAttribute("aria-valuetext", `${state.answered_count} of ${state.total} complete`);
    $("progress-fill").style.width = `${percent}%`;
    $("image-navigator").replaceChildren();
    state.records.forEach((row, index) => {
      const complete = isComplete(row), partial = fields.some((field) => row[field] !== null && row[field] !== "");
      const button = document.createElement("button"); button.type = "button";
      button.className = `nav-item${complete ? " answered" : partial ? " partial" : ""}`; button.textContent = String(index + 1);
      button.setAttribute("aria-label", `Image ${index + 1}, ${complete ? "complete" : partial ? "partial draft" : "unanswered"}`);
      if (index === currentIndex) button.setAttribute("aria-current", "true");
      button.addEventListener("click", () => navigate(index)); $("image-navigator").append(button);
    });
  }
  function renderRecord() {
    if (!state || state.completed) return;
    cancelAutosave(); dirty = false; editVersion += 1; clearErrors();
    const row = state.records[currentIndex];
    $("item-title").textContent = `Image ${currentIndex + 1} of ${state.total}`;
    $("boundary-definition").textContent = row.boundary_definition;
    for (const field of fields) $(field).value = row[field] ?? "";
    const hasDraft = fields.some((field) => row[field] !== null && row[field] !== "");
    savedStatus(hasDraft ? "Saved response restored from the server." : "Unanswered — no response selected.", hasDraft ? "saved" : "empty");
    resetZoom(); imageReady = false; $("current-image").hidden = true;
    $("image-status").hidden = false; $("image-status").textContent = "Loading image…";
    const run = generation, opaque = row.opaque_id;
    const stillCurrent = () => generation === run && state && state.records[currentIndex].opaque_id === opaque;
    $("current-image").onload = () => { if (!stillCurrent()) return; imageReady = true; $("current-image").hidden = false; $("image-status").hidden = true; updateButtons(); };
    $("current-image").onerror = () => {
      if (!stillCurrent()) return;
      imageReady = false; $("image-status").hidden = false;
      $("image-status").textContent = "Image unavailable. Do not annotate it. Check the connection and reload the saved draft.";
      $("workspace-error-text").textContent = "The supplied image did not load. Reload the saved draft to retry.";
      $("workspace-error").hidden = false; $("reload-draft").hidden = false; updateButtons();
    };
    $("current-image").src = `/api/images/${encodeURIComponent(opaque)}`;
    updateProgress(); updateButtons();
  }
  function enteredFields() {
    const value = {};
    for (const field of fields) value[field] = field === "rationale" ? $(field).value : $(field).value || null;
    return value;
  }
  function validCurrent() {
    clearErrors();
    if (!imageReady) { savedStatus("Wait for the supplied image to load before completing this response.", "error"); return false; }
    let firstInvalid = null;
    const messages = { category: "Choose a category.", cue: "Choose present, absent, or uncertain.", target_visibility: "Choose the target visibility.", rationale: "Write your own nonempty rationale, up to 4,000 characters." };
    for (const field of fields) {
      const value = $(field).value;
      const valid = field === "rationale" ? Boolean(value.trim()) && value.length <= 4000 : choices[field].includes(value);
      if (!valid) { $(field).setAttribute("aria-invalid", "true"); $(`${field}-error`).textContent = messages[field]; $(`${field}-error`).hidden = false; firstInvalid ||= $(field); }
    }
    if (firstInvalid) { firstInvalid.focus(); savedStatus("Complete the highlighted fields before Save & Next.", "error"); return false; }
    return true;
  }
  function scheduleAutosave() {
    cancelAutosave();
    if (!state || state.completed || !dirty || busy || stale) return;
    const run = generation;
    saveTimer = window.setTimeout(() => { saveTimer = null; if (run === generation) void saveCurrent(false); }, AUTOSAVE_MS);
  }
  async function saveCurrent(complete = false) {
    cancelAutosave(); const run = generation;
    // One write at a time. Explicit save/navigation waits for the pending draft,
    // then snapshots the newest input with the revision returned by that write.
    while (savePromise) { const success = await savePromise; if (!success || run !== generation) return false; }
    if (!state || state.completed || stale || run !== generation) return false;
    if (complete && !validCurrent()) return false;
    if (!dirty && !complete) return true;
    const version = editVersion;
    const request = { opaque_id: state.records[currentIndex].opaque_id, fields: enteredFields(), revision: state.revision, complete };
    savedStatus("Saving privately to the server…", "saving");
    const operation = (async () => {
      try {
        const next = await api("/api/save", request);
        if (run !== generation) return false;
        state = validateState(next);
        dirty = editVersion !== version;
        clearErrors(); updateProgress();
        savedStatus(dirty ? "Earlier edits saved; newer changes are waiting to save…" : "Saved — confirmed by the server.", dirty ? "unsaved" : "saved");
        return true;
      } catch (error) { if (run === generation) handleError(error); return false; }
    })();
    savePromise = operation; updateButtons();
    const success = await operation;
    if (run === generation && savePromise === operation) {
      savePromise = null; updateButtons();
      if (success && dirty) scheduleAutosave();
    }
    return success;
  }
  async function action(callback) {
    if (!state || busy || stale || state.completed) return;
    const run = generation; busy = true; cancelAutosave(); updateButtons();
    try { await callback(); }
    catch (error) { if (run === generation) handleError(error); }
    finally { if (run === generation) { busy = false; updateButtons(); } }
  }
  async function navigate(index) {
    if (!state || index === currentIndex || index < 0 || index >= state.total) return;
    await action(async () => { if (await saveCurrent(false)) { currentIndex = index; renderRecord(); $("item-title").scrollIntoView({ block: "nearest" }); } });
  }
  function renderCompletion() {
    dirty = false; cancelAutosave(); if ($("finish-dialog").open) $("finish-dialog").close(); screen("complete");
    for (const field of fields) $(field).value = "";
    $("current-image").removeAttribute("src"); $("current-image").hidden = true; $("image-navigator").replaceChildren();
    $("boundary-definition").textContent = "";
    $("receipt-rater").textContent = state.rater_id; $("receipt-sha").textContent = state.receipt.sha256;
    $("complete-error").hidden = true; $("confirm-rater-id").textContent = "";
    for (const suffix of attestations) $(`finish-${suffix}`).checked = false;
    $("logout").disabled = false; $("complete-logout").disabled = false; window.scrollTo(0, 0);
  }
  async function logout() {
    if (busy) return;
    const run = generation; busy = true; cancelAutosave(); updateButtons();
    try {
      if (state && !state.completed && (dirty || savePromise) && !(await saveCurrent(false))) {
        if (run !== generation || !window.confirm("Your latest edits were not confirmed saved. Sign out anyway and discard only the unsaved edits on this screen? Previously saved work remains on the server.")) return;
      }
      await api("/api/logout", {});
      if (run !== generation) return;
      announceSessionChange(); welcome({ enrollment_required: false }, "Signed out. Your saved review is retained privately.");
    } catch (error) {
      if (run !== generation) return;
      if (error.status === 401 || error.status === 403) { announceSessionChange(); welcome({ enrollment_required: false }, "Your session has ended. Saved work is retained."); }
      else if (state?.completed) { $("complete-error").textContent = `Sign-out was not confirmed. ${error.message}`; $("complete-error").hidden = false; }
      else handleError(error);
    } finally { if (run === generation) { busy = false; updateButtons(); } }
  }

  function resetZoom() { zoom = 1; panX = 0; panY = 0; dragging = null; applyZoom(); }
  function applyZoom() {
    $("current-image").style.transform = `translate(${panX}px, ${panY}px) scale(${zoom})`;
    $("zoom-value").textContent = `${Math.round(zoom * 100)}%`;
    $("image-viewport").classList.toggle("zoomed", zoom > 1); $("image-viewport").classList.remove("dragging");
    $("zoom-out").disabled = zoom <= 1; $("zoom-in").disabled = zoom >= 4;
  }
  $("zoom-in").addEventListener("click", () => { zoom = Math.min(4, zoom + .25); applyZoom(); });
  $("zoom-out").addEventListener("click", () => { zoom = Math.max(1, zoom - .25); if (zoom === 1) { panX = 0; panY = 0; } applyZoom(); });
  $("zoom-reset").addEventListener("click", resetZoom);
  $("image-viewport").addEventListener("pointerdown", (event) => { if (zoom <= 1) return; dragging = { x: event.clientX - panX, y: event.clientY - panY }; $("image-viewport").setPointerCapture(event.pointerId); $("image-viewport").classList.add("dragging"); });
  $("image-viewport").addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const bounds = $("image-viewport").getBoundingClientRect();
    panX = Math.max(-bounds.width * (zoom - 1) / 2, Math.min(bounds.width * (zoom - 1) / 2, event.clientX - dragging.x));
    panY = Math.max(-bounds.height * (zoom - 1) / 2, Math.min(bounds.height * (zoom - 1) / 2, event.clientY - dragging.y));
    applyZoom(); $("image-viewport").classList.add("dragging");
  });
  for (const event of ["pointerup", "pointercancel"]) $("image-viewport").addEventListener(event, () => { dragging = null; $("image-viewport").classList.remove("dragging"); });

  function checked(prefix) { return attestations.every((suffix) => $(`${prefix}-${suffix}`).checked); }
  $("enroll-form").addEventListener("submit", async (event) => {
    event.preventDefault(); if (busy || !enrollmentToken) return;
    if (!$("enroll-form").reportValidity() || !checked("enroll")) return;
    if ($("enroll-password").value !== $("confirm-password").value) { $("enroll-error").textContent = "The passwords do not match."; $("enroll-error").hidden = false; return; }
    const run = generation; busy = true; $("enroll-submit").disabled = true; $("enroll-error").hidden = true;
    try {
      const session = await api("/api/enroll", {
        rater_id: $("rater-id").value.trim(), password: $("enroll-password").value, confirm_password: $("confirm-password").value,
        independent_blinded: true, genuine_third_human: true, did_not_annotate_original_assignments: true, no_forbidden_materials_viewed: true,
      });
      if (run !== generation) return;
      initializeSession(session); announceSessionChange(); window.scrollTo(0, 0);
    } catch (error) {
      if (run !== generation) return;
      $("enroll-error").textContent = error.status === 409 ? "An account already exists. Refresh this page and sign in with the password created here; do not create a second submission." : error.message;
      $("enroll-error").hidden = false;
      if ([0, 403, 409].includes(error.status)) $("retry-connection").hidden = false;
    } finally { if (run === generation) { $("enroll-password").value = ""; $("confirm-password").value = ""; busy = false; $("enroll-submit").disabled = false; updateButtons(); } }
  });
  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault(); if (busy) return;
    const run = generation; busy = true; $("login-submit").disabled = true; $("login-error").hidden = true;
    try {
      const session = await api("/api/login", { password: $("password").value });
      if (run !== generation) return;
      initializeSession(session); announceSessionChange(); window.scrollTo(0, 0);
    } catch (error) { if (run === generation) { $("login-error").textContent = error.message; $("login-error").hidden = false; } }
    finally { if (run === generation) { $("password").value = ""; busy = false; $("login-submit").disabled = false; updateButtons(); } }
  });
  $("retry-connection").addEventListener("click", restoreSession);
  for (const field of fields) $(field).addEventListener("input", () => {
    if (!state || busy || stale || state.completed) return;
    dirty = true; editVersion += 1; $(field).removeAttribute("aria-invalid"); $(`${field}-error`).hidden = true;
    savedStatus("Unsaved changes — saving after a short pause…", "unsaved"); updateButtons(); scheduleAutosave();
  });
  $("annotation-form").addEventListener("submit", (event) => {
    event.preventDefault(); void action(async () => {
      if (!(await saveCurrent(true))) return;
      if (currentIndex + 1 < state.total) { currentIndex += 1; renderRecord(); }
      else if (state.answered_count < state.total) { currentIndex = state.records.findIndex((row) => !isComplete(row)); renderRecord(); }
      else { savedStatus("All 32 responses saved. Review your work, then choose Finish review.", "saved"); }
    });
  });
  $("save-draft").addEventListener("click", () => action(async () => {
    const changed = dirty || savePromise !== null;
    if (await saveCurrent(false)) savedStatus(changed ? "Saved — confirmed by the server." : "No changes to save.", changed ? "saved" : "empty");
  }));
  $("previous").addEventListener("click", () => navigate(currentIndex - 1));
  $("first-unanswered").addEventListener("click", () => action(async () => {
    if (!(await saveCurrent(false))) return;
    const index = state.records.findIndex((row) => !isComplete(row));
    if (index >= 0) { currentIndex = index; renderRecord(); } else savedStatus("All responses are complete and saved. You can review or finish.", "saved");
  }));
  $("reload-draft").addEventListener("click", () => {
    if (busy || savePromise) return;
    if (dirty && !window.confirm("Reload the server’s saved draft? Unsaved edits on this screen will be discarded.")) return;
    void restoreSession();
  });
  $("finish").addEventListener("click", () => {
    if (!state || busy || savePromise || dirty || stale || state.completed || state.answered_count !== state.total) return;
    $("confirm-rater-id").textContent = state.rater_id;
    for (const suffix of attestations) $(`finish-${suffix}`).checked = false;
    $("confirm-finish").disabled = true; $("finish-error").hidden = true; $("finish-dialog").showModal();
  });
  for (const suffix of attestations) $(`finish-${suffix}`).addEventListener("change", () => { $("confirm-finish").disabled = busy || !checked("finish"); });
  $("cancel-finish").addEventListener("click", () => { if (!busy) $("finish-dialog").close(); });
  $("finish-dialog").addEventListener("cancel", (event) => { if (busy) event.preventDefault(); });
  $("finish-form").addEventListener("submit", async (event) => {
    event.preventDefault(); if (!state || busy || dirty || savePromise || stale || !checked("finish")) return;
    const run = generation; busy = true; updateButtons(); $("confirm-finish").disabled = true; $("cancel-finish").disabled = true;
    for (const suffix of attestations) $(`finish-${suffix}`).disabled = true;
    try {
      const next = await api("/api/finish", { revision: state.revision, rater_id: state.rater_id, independent_blinded: true,
        attestations: { genuine_third_human: true, did_not_annotate_original_assignments: true, no_forbidden_materials_viewed: true } });
      if (run !== generation) return;
      state = validateState(next); if (!state.completed) throw new Error("Completion was not confirmed. Do not treat this review as finished.");
      renderCompletion();
    } catch (error) {
      if (run !== generation) return;
      if ([401, 403, 409].includes(error.status)) { $("finish-dialog").close(); handleError(error); }
      else { $("finish-error").textContent = `${error.message} If the connection was interrupted, keep reviewing and reload the saved draft to check the receipt before retrying.`; $("finish-error").hidden = false; }
    } finally {
      if (run === generation) {
        busy = false; $("cancel-finish").disabled = false; for (const suffix of attestations) $(`finish-${suffix}`).disabled = false;
        $("confirm-finish").disabled = !checked("finish"); updateButtons();
      }
    }
  });
  $("logout").addEventListener("click", logout); $("complete-logout").addEventListener("click", logout);
  document.querySelector(".brand").addEventListener("click", async (event) => {
    event.preventDefault(); if (busy) return;
    if (state && !state.completed) await action(async () => { if (await saveCurrent(false)) await restoreSession(); });
    else await restoreSession();
  });
  window.addEventListener("pagehide", () => { clearSensitive(); screen("loading"); });
  window.addEventListener("pageshow", () => { void restoreSession(); });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") expirePrivateView(); });
  window.addEventListener("focus", expirePrivateView);
  window.addEventListener("beforeunload", (event) => { if (dirty || busy || savePromise) { event.preventDefault(); event.returnValue = ""; } });
})();
