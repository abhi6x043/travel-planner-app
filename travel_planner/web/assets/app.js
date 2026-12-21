import { LUCIDE_ICONS, STAGES } from "./loading-stages.js";

const API_URL = "/api/v1/plans";
const EXPORT_URL = "/api/v1/plans/pdf";
const PHRASE_INTERVAL_MS = 4000;
const LONG_WAIT_MS = 20000;
const STAGE_DRAW_DURATION = 110;
const EXPORT_READY_LABEL = "Export PDF";
const EXPORT_BUSY_LABEL = "Preparing PDF...";
const EXPORT_ERROR_MESSAGE =
  "We could not create the PDF. Your plan is still here.";
const SVG_NS = ["http:", "//www.w3.org", "/2000/svg"].join("");
const GENERIC_ICON_PATHS = Object.freeze([
  "M5 12h14",
  "M12 5v14",
]);

const FIELD_IDS = Object.freeze({
  destination: "destination",
  days: "days",
  start: "start",
  date: "date",
  people: "people",
  budget: "budget",
  source: "source",
});

const TIME_PATTERN = /^(?:[01]\d|2[0-3]):[0-5]\d$/;
const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;

const dom = {
  form: document.getElementById("trip-form"),
  destination: document.getElementById("destination"),
  days: document.getElementById("days"),
  start: document.getElementById("start"),
  date: document.getElementById("date"),
  people: document.getElementById("people"),
  budget: document.getElementById("budget"),
  source: document.getElementById("source"),
  errorSummary: document.getElementById("form-error-summary"),
  errorSummaryTitle: document.getElementById("form-error-title"),
  errorList: document.getElementById("form-error-list"),
  preparationView: document.getElementById("preparation-view"),
  preparationTitle: document.getElementById("preparation-title"),
  loadingStage: document.getElementById("loading-stage"),
  statusPhrase: document.getElementById("status-phrase"),
  longWait: document.getElementById("long-wait"),
  cancelRequest: document.getElementById("cancel-request"),
  planView: document.getElementById("plan-view"),
  planTitle: document.getElementById("plan-title"),
  planMeta: document.getElementById("plan-meta"),
  routeSummary: document.getElementById("route-summary"),
  timingSummary: document.getElementById("timing-summary"),
  budgetBanner: document.getElementById("budget-banner"),
  budgetBody: document.getElementById("budget-body"),
  warnings: document.getElementById("warnings"),
  attractionsList: document.getElementById("attractions-list"),
  costBody: document.getElementById("cost-body"),
  itinerary: document.getElementById("itinerary"),
  appStatus: document.getElementById("app-status"),
  newTrip: document.getElementById("new-trip"),
  exportPlan: document.getElementById("export-plan"),
  exportPlanLabel: document.getElementById("export-plan-label"),
  exportStatus: document.getElementById("export-status"),
  exportError: document.getElementById("export-error"),
  exportErrorMessage: document.getElementById("export-error-message"),
  exportRetry: document.getElementById("export-retry"),
  exportPrint: document.getElementById("export-print"),
  errorView: document.getElementById("error-view"),
  errorTitle: document.getElementById("error-title"),
  errorMessage: document.getElementById("error-message"),
  retryPlan: document.getElementById("retry-plan"),
  startOver: document.getElementById("start-over"),
};

const state = {
  requestId: 0,
  abortController: null,
  phraseTimer: null,
  longWaitTimer: null,
  stageIndex: 0,
  stageToken: 0,
  vivus: null,
  lastPayload: null,
  lastValues: null,
  currentPlan: null,
  exportController: null,
  exportRequestId: 0,
  exportBusy: false,
};

let animationAvailable = true;
let vivusModulePromise = null;

function makeElement(tagName, className = "", text = "") {
  const element = document.createElement(tagName);
  if (className) {
    element.className = className;
  }
  if (text !== undefined && text !== null) {
    element.textContent = String(text);
  }
  return element;
}

function setState(nextState) {
  document.body.dataset.state = nextState;
  dom.form.hidden = nextState !== "idle";
  dom.preparationView.hidden = nextState !== "preparing";
  dom.planView.hidden = nextState !== "success";
  dom.errorView.hidden = nextState !== "error";
  dom.preparationView.setAttribute(
    "aria-busy",
    nextState === "preparing" ? "true" : "false",
  );
  dom.planView.setAttribute("aria-busy", "false");
}

function prefersReducedMotion() {
  return (
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

function setPhrase(text) {
  dom.statusPhrase.textContent = text;
}

function destroyVivus() {
  if (state.vivus === null) {
    return;
  }
  try {
    state.vivus.stop();
    state.vivus.destroy();
  } catch {
    // Ignore cleanup failures from the optional animation library.
  }
  state.vivus = null;
}

function clearStageMount() {
  destroyVivus();
  state.stageToken += 1;
  if (dom.loadingStage) {
    dom.loadingStage.replaceChildren();
    dom.loadingStage.classList.remove("is-static");
  }
}

function clearPreparationTimers() {
  if (state.phraseTimer !== null) {
    window.clearInterval(state.phraseTimer);
    state.phraseTimer = null;
  }
  if (state.longWaitTimer !== null) {
    window.clearTimeout(state.longWaitTimer);
    state.longWaitTimer = null;
  }
  clearStageMount();
}

function invalidateRequest() {
  state.requestId += 1;
  if (state.abortController !== null) {
    state.abortController.abort();
    state.abortController = null;
  }
  abortExport({ clearPlan: true });
  clearPreparationTimers();
}

function loadVivus() {
  if (!animationAvailable) {
    return Promise.resolve(null);
  }
  if (vivusModulePromise === null) {
    vivusModulePromise = import("./vendor/vivus.module.js")
      .then((module) => module.default || null)
      .catch(() => {
        animationAvailable = false;
        return null;
      });
  }
  return vivusModulePromise;
}

function createStageSvg(stage) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "loading-stage-icon");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.6");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("focusable", "false");

  const paths = LUCIDE_ICONS[stage.icon] || GENERIC_ICON_PATHS;
  for (const pathData of paths) {
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", pathData);
    svg.append(path);
  }
  return svg;
}

function drawStage(stage) {
  if (!dom.loadingStage) {
    return;
  }
  destroyVivus();
  state.stageToken += 1;
  const token = state.stageToken;
  const svg = createStageSvg(stage);
  dom.loadingStage.replaceChildren(svg);
  dom.loadingStage.classList.remove("is-static");

  if (prefersReducedMotion() || !animationAvailable) {
    dom.loadingStage.classList.add("is-static");
    return;
  }

  loadVivus().then((Vivus) => {
    if (
      token !== state.stageToken ||
      state.phraseTimer === null ||
      !svg.isConnected
    ) {
      return;
    }
    if (!Vivus) {
      dom.loadingStage.classList.add("is-static");
      return;
    }
    try {
      const instance = new Vivus(
        svg,
        {
          type: "oneByOne",
          start: "manual",
          duration: STAGE_DRAW_DURATION,
          animTimingFunction: Vivus.EASE_OUT,
          pathTimingFunction: Vivus.EASE,
        },
        () => {},
      );
      state.vivus = instance;
      instance.play();
    } catch {
      dom.loadingStage.classList.add("is-static");
    }
  });
}

function renderStage() {
  const stage = STAGES[state.stageIndex] || STAGES[0];
  if (!stage) {
    setPhrase("Building your route");
    return;
  }
  setPhrase(stage.phrase);
  drawStage(stage);
}

function advanceStage() {
  if (STAGES.length === 0) {
    return;
  }
  state.stageIndex = (state.stageIndex + 1) % STAGES.length;
  renderStage();
}

function startPreparation() {
  clearPreparationTimers();
  state.stageIndex = 0;
  dom.longWait.hidden = true;
  setState("preparing");
  dom.preparationTitle.focus({ preventScroll: true });
  renderStage();
  state.phraseTimer = window.setInterval(advanceStage, PHRASE_INTERVAL_MS);
  state.longWaitTimer = window.setTimeout(() => {
    dom.longWait.hidden = false;
  }, LONG_WAIT_MS);
}

function showForm({ focus = false, select = false } = {}) {
  clearPreparationTimers();
  setState("idle");
  if (focus) {
    dom.destination.focus();
    if (select) {
      dom.destination.select();
    }
  }
}

function announce(message) {
  dom.appStatus.textContent = "";
  window.requestAnimationFrame(() => {
    dom.appStatus.textContent = message;
  });
}

function announceExport(message) {
  if (!dom.exportStatus) {
    return;
  }
  dom.exportStatus.textContent = "";
  window.requestAnimationFrame(() => {
    dom.exportStatus.textContent = message;
  });
}

function setExportBusy(busy) {
  state.exportBusy = busy;
  if (!dom.exportPlan) {
    return;
  }
  dom.exportPlan.disabled = busy;
  dom.exportPlan.setAttribute("aria-busy", busy ? "true" : "false");
  if (dom.exportPlanLabel) {
    dom.exportPlanLabel.textContent = busy
      ? EXPORT_BUSY_LABEL
      : EXPORT_READY_LABEL;
  }
}

function hideExportError() {
  if (dom.exportError) {
    dom.exportError.hidden = true;
  }
}

function showExportError(message = EXPORT_ERROR_MESSAGE) {
  if (dom.exportErrorMessage) {
    dom.exportErrorMessage.textContent = message;
  }
  if (dom.exportError) {
    dom.exportError.hidden = false;
  }
  announceExport(message);
}

function abortExport({ clearPlan = false } = {}) {
  state.exportRequestId += 1;
  if (state.exportController !== null) {
    state.exportController.abort();
    state.exportController = null;
  }
  setExportBusy(false);
  hideExportError();
  if (dom.exportStatus) {
    dom.exportStatus.textContent = "";
  }
  if (clearPlan) {
    state.currentPlan = null;
  }
}

function buildLocalExportFilename(plan) {
  const trip =
    plan && typeof plan === "object" && plan.trip && typeof plan.trip === "object"
      ? plan.trip
      : {};
  const destination =
    trip.destination && typeof trip.destination === "object"
      ? trip.destination.name
      : "";
  const raw = typeof destination === "string" ? destination : "";
  const ascii = (
    typeof raw.normalize === "function" ? raw.normalize("NFKD") : raw
  ).replace(/[\u0300-\u036f]/g, "");
  let sanitized = ascii
    .replace(/[^A-Za-z0-9]+/g, "-")
    .replace(/-{2,}/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 40)
    .replace(/^-+|-+$/g, "");
  if (!sanitized) {
    sanitized = "Trip";
  }
  const today = new Date().toISOString().slice(0, 10);
  return `Travel-Plan-${sanitized}-${today}.pdf`;
}

function parseContentDispositionFilename(headerValue) {
  if (typeof headerValue !== "string" || !headerValue) {
    return null;
  }
  const extended = /filename\*\s*=\s*([^;]+)/i.exec(headerValue);
  if (extended) {
    let value = extended[1].trim().replace(/^["']|["']$/g, "");
    const parts = value.split("''");
    if (parts.length > 1) {
      value = parts.slice(1).join("''");
    }
    try {
      value = decodeURIComponent(value);
    } catch {
      // Keep the raw value when it is not valid percent-encoding.
    }
    value = value.replace(/[\r\n]/g, "").split(/[\\/]/).pop();
    if (value) {
      return value;
    }
  }
  const plain = /filename\s*=\s*(?:"([^"]*)"|([^;]+))/i.exec(headerValue);
  if (plain) {
    const value = (plain[1] ?? plain[2] ?? "")
      .trim()
      .replace(/[\r\n]/g, "")
      .split(/[\\/]/)
      .pop();
    if (value) {
      return value;
    }
  }
  return null;
}

function printPlan(plan = state.currentPlan) {
  if (typeof window.print !== "function") {
    showExportError();
    return;
  }
  const filename = buildLocalExportFilename(plan);
  const previousTitle = document.title;
  let restored = false;
  const restoreTitle = () => {
    if (restored) {
      return;
    }
    restored = true;
    document.title = previousTitle;
    window.removeEventListener("afterprint", restoreTitle);
  };
  document.title = filename;
  window.addEventListener("afterprint", restoreTitle);
  window.setTimeout(restoreTitle, 1500);
  try {
    window.print();
  } catch {
    restoreTitle();
    showExportError();
  }
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.rel = "noopener";
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function handleExport() {
  if (!state.currentPlan || state.exportBusy) {
    return;
  }

  hideExportError();
  state.exportRequestId += 1;
  const requestId = state.exportRequestId;
  if (state.exportController !== null) {
    state.exportController.abort();
  }
  const controller = new AbortController();
  state.exportController = controller;
  setExportBusy(true);
  announceExport("Preparing your PDF.");

  try {
    const response = await window.fetch(EXPORT_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(state.currentPlan),
      signal: controller.signal,
    });

    if (requestId !== state.exportRequestId) {
      return;
    }

    if (!response.ok) {
      await readJson(response);
      throw new Error("export_failed");
    }

    const blob = await response.blob();
    if (requestId !== state.exportRequestId) {
      return;
    }

    const filename =
      parseContentDispositionFilename(
        response.headers.get("Content-Disposition"),
      ) || buildLocalExportFilename(state.currentPlan);
    triggerDownload(blob, filename);
    if (state.exportController === controller) {
      state.exportController = null;
    }
    setExportBusy(false);
    announceExport("PDF downloaded.");
  } catch (error) {
    if (requestId !== state.exportRequestId) {
      return;
    }
    if (error && error.name === "AbortError") {
      if (state.exportController === controller) {
        state.exportController = null;
        setExportBusy(false);
      }
      return;
    }
    if (state.exportController === controller) {
      state.exportController = null;
    }
    setExportBusy(false);
    showExportError();
  }
}

function fieldControl(fieldName) {
  const id = FIELD_IDS[fieldName];
  return id ? document.getElementById(id) : null;
}

function setFieldError(fieldName, message) {
  const control = fieldControl(fieldName);
  if (!control) {
    return;
  }
  const inline = document.getElementById(`${control.id}-error`);
  control.setAttribute("aria-invalid", "true");
  if (inline) {
    inline.textContent = message;
    inline.hidden = false;
  }
}

function clearFieldError(fieldName) {
  const control = fieldControl(fieldName);
  if (!control) {
    return;
  }
  const inline = document.getElementById(`${control.id}-error`);
  control.removeAttribute("aria-invalid");
  if (inline) {
    inline.textContent = "";
    inline.hidden = true;
  }
}

function clearAllErrors() {
  Object.keys(FIELD_IDS).forEach(clearFieldError);
  dom.errorList.replaceChildren();
  dom.errorSummary.hidden = true;
}

function showErrorSummary(errors, title = "Please check your trip details") {
  dom.errorSummaryTitle.textContent = title;
  dom.errorList.replaceChildren();
  const seen = new Set();

  for (const error of errors) {
    const message = String(error.message || "").trim();
    if (!message) {
      continue;
    }
    const key = `${error.field}:${message}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);

    const item = document.createElement("li");
    const fieldName = error.field;
    if (FIELD_IDS[fieldName]) {
      const link = document.createElement("a");
      link.href = `#${FIELD_IDS[fieldName]}`;
      link.textContent = message;
      link.addEventListener("click", (event) => {
        event.preventDefault();
        const control = fieldControl(fieldName);
        if (control) {
          control.focus();
        }
      });
      item.append(link);
    } else {
      item.textContent = message;
    }
    dom.errorList.append(item);
  }

  dom.errorSummary.hidden = false;
  dom.errorSummary.focus();
}

function readForm() {
  return {
    destination: dom.destination.value.trim(),
    days: dom.days.value.trim(),
    start: dom.start.value.trim(),
    date: dom.date.value.trim(),
    people: dom.people.value.trim(),
    budget: dom.budget.value.trim(),
    source: dom.source.value.trim(),
  };
}

function isValidDate(value) {
  const match = DATE_PATTERN.exec(value);
  if (!match) {
    return false;
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const parsed = new Date(Date.UTC(year, month - 1, day));
  return (
    parsed.getUTCFullYear() === year &&
    parsed.getUTCMonth() === month - 1 &&
    parsed.getUTCDate() === day
  );
}

function validate(values) {
  const errors = [];

  if (!values.destination) {
    errors.push({
      field: "destination",
      message: "Enter a destination to plan your trip.",
    });
  } else if (values.destination.length > 200) {
    errors.push({
      field: "destination",
      message: "Keep the destination to 200 characters or fewer.",
    });
  }

  if (values.days !== "") {
    const days = Number(values.days);
    if (!Number.isFinite(days) || !Number.isInteger(days) || days < 1) {
      errors.push({
        field: "days",
        message: "Enter a whole number of days, at least 1.",
      });
    }
  }

  if (values.people !== "") {
    const people = Number(values.people);
    if (!Number.isFinite(people) || !Number.isInteger(people) || people < 1) {
      errors.push({
        field: "people",
        message: "Enter a whole number of travellers, at least 1.",
      });
    }
  }

  if (values.budget !== "") {
    const budget = Number(values.budget);
    if (!Number.isFinite(budget) || budget < 0) {
      errors.push({
        field: "budget",
        message: "Enter a budget of 0 or more.",
      });
    }
  }

  if (values.start && !TIME_PATTERN.test(values.start)) {
    errors.push({
      field: "start",
      message: "Use a 24-hour time such as 08:00.",
    });
  }

  if (values.date && !isValidDate(values.date)) {
    errors.push({
      field: "date",
      message: "Use a valid date.",
    });
  }

  if (values.source) {
    if (values.source.length > 200) {
      errors.push({
        field: "source",
        message: "Keep the origin to 200 characters or fewer.",
      });
    } else {
      const parts = values.source.split(",").map((part) => part.trim());
      if (parts.length === 2) {
        const lat = Number(parts[0]);
        const lon = Number(parts[1]);
        if (
          Number.isFinite(lat) &&
          Number.isFinite(lon) &&
          (lat < -90 || lat > 90 || lon < -180 || lon > 180)
        ) {
          errors.push({
            field: "source",
            message:
              "Coordinates must be within -90 to 90 latitude and -180 to 180 longitude.",
          });
        }
      }
    }
  }

  return errors;
}

function toPayload(values) {
  const payload = { destination: values.destination };

  if (values.days !== "") {
    payload.days = Number(values.days);
  }
  if (values.start !== "") {
    payload.start = values.start;
  }
  if (values.date !== "") {
    payload.date = values.date;
  }
  if (values.people !== "") {
    payload.people = Number(values.people);
  }
  if (values.budget !== "") {
    payload.budget = Number(values.budget);
  }
  if (values.source !== "") {
    payload.source = values.source;
  }

  return payload;
}

function mapServerField(fieldName) {
  if (typeof fieldName !== "string" || !fieldName) {
    return null;
  }
  const name = fieldName.split(".")[0];
  return Object.prototype.hasOwnProperty.call(FIELD_IDS, name) ? name : null;
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function finishActiveRequest() {
  state.abortController = null;
  clearPreparationTimers();
}

function applyServerValidation(data) {
  clearAllErrors();
  const rawDetails =
    data && data.error && Array.isArray(data.error.details)
      ? data.error.details
      : [];
  const errors = [];

  for (const detail of rawDetails) {
    const message =
      typeof detail.message === "string" && detail.message.trim()
        ? detail.message
        : "Check this field.";
    const fieldName = mapServerField(detail.field);
    if (fieldName) {
      setFieldError(fieldName, message);
      errors.push({ field: fieldName, message });
    } else {
      errors.push({ field: "body", message });
    }
  }

  if (errors.length === 0) {
    errors.push({
      field: "body",
      message:
        "The planner could not accept these details. Check your inputs and try again.",
    });
  }

  showForm({ focus: false });
  showErrorSummary(errors, "The planner needs different details");
}

function showError(title, message, canRetry) {
  clearPreparationTimers();
  dom.errorTitle.textContent = title;
  dom.errorMessage.textContent = message;
  dom.retryPlan.hidden = !canRetry;
  setState("error");
  dom.errorTitle.focus();
}

async function runPlanRequest(payload) {
  invalidateRequest();
  const requestId = state.requestId;
  const controller = new AbortController();
  state.abortController = controller;
  startPreparation();

  try {
    const response = await window.fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (requestId !== state.requestId) {
      return;
    }

    if (response.status === 422) {
      const data = await readJson(response);
      if (requestId !== state.requestId) {
        return;
      }
      finishActiveRequest();
      applyServerValidation(data);
      return;
    }

    if (!response.ok) {
      const data = await readJson(response);
      if (requestId !== state.requestId) {
        return;
      }
      finishActiveRequest();
      const serverMessage =
        data && data.error && typeof data.error.message === "string"
          ? data.error.message
          : "The planning service could not complete this trip.";
      showError(
        "We could not finish your plan",
        `${serverMessage} Your details are still here, so you can retry.`,
        true,
      );
      return;
    }

    const plan = await response.json();
    if (requestId !== state.requestId) {
      return;
    }

    finishActiveRequest();
    renderPlan(plan);
    setState("success");
    dom.planTitle.focus();
    announce("Your itinerary is ready.");
  } catch (error) {
    if (requestId !== state.requestId) {
      return;
    }
    if (error && error.name === "AbortError") {
      return;
    }
    finishActiveRequest();
    showError(
      "We could not reach the planner",
      "The planning service was interrupted or unreachable. Check that the server is running, then retry. Your details are still here.",
      true,
    );
  }
}

async function handleSubmit(event) {
  event.preventDefault();
  if (document.body.dataset.state === "preparing") {
    return;
  }

  clearAllErrors();
  const values = readForm();
  state.lastValues = values;
  const errors = validate(values);

  if (errors.length > 0) {
    setState("idle");
    errors.forEach((error) => setFieldError(error.field, error.message));
    showErrorSummary(errors);
    return;
  }

  const payload = toPayload(values);
  state.lastPayload = payload;
  await runPlanRequest(payload);
}

function handleFieldEdit(event) {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }
  const fieldName = Object.keys(FIELD_IDS).find(
    (name) => FIELD_IDS[name] === target.id,
  );
  if (fieldName) {
    clearFieldError(fieldName);
  }
  if (!dom.form.querySelector('[aria-invalid="true"]')) {
    dom.errorSummary.hidden = true;
    dom.errorList.replaceChildren();
  }
}

function adjustNumberField(input, delta, minimum) {
  const raw = input.value.trim();
  const current = Number(raw);
  const next =
    raw === "" || !Number.isFinite(current)
      ? minimum
      : Math.max(minimum, Math.trunc(current) + delta);
  input.value = String(next);
  input.dispatchEvent(new Event("input", { bubbles: true }));
}

function handleQuickAction(event) {
  const target = event.target;
  if (!(target instanceof Element)) {
    return;
  }
  const button = target.closest("button");
  if (!(button instanceof HTMLButtonElement)) {
    return;
  }

  if (button.dataset.destination !== undefined) {
    dom.destination.value = button.dataset.destination;
    dom.destination.dispatchEvent(new Event("input", { bubbles: true }));
    return;
  }

  if (button.dataset.budget !== undefined) {
    dom.budget.value = button.dataset.budget;
    dom.budget.dispatchEvent(new Event("input", { bubbles: true }));
    return;
  }

  if (button.dataset.stepTarget) {
    const input = document.getElementById(button.dataset.stepTarget);
    const delta = Number(button.dataset.step);
    if (input instanceof HTMLInputElement && Number.isFinite(delta)) {
      adjustNumberField(input, delta, 1);
    }
  }
}

function returnToForm({ selectDestination = false, message = "" } = {}) {
  invalidateRequest();
  clearAllErrors();
  showForm({ focus: true, select: selectDestination });
  if (message) {
    announce(message);
  }
}

function cancelPreparation() {
  invalidateRequest();
  showForm({ focus: true });
  announce("Trip cancelled. You can edit your details.");
}

function retryPlan() {
  if (state.lastPayload) {
    runPlanRequest(state.lastPayload);
    return;
  }
  returnToForm({ message: "Back to your trip details." });
}

function formatDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function formatNumber(value, maximumFractionDigits = 1) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return "Not returned";
  }
  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits,
  }).format(number);
}

function formatCurrency(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return "Not returned";
  }
  return `Rs. ${new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: 2,
  }).format(number)}`;
}

function formatPercent(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return "Not returned";
  }
  return `${formatNumber(number * 100, 2)}%`;
}

function appendStats(container, rows) {
  const list = makeElement("dl", "stat-list");
  for (const [label, value] of rows) {
    const row = makeElement("div", "stat-row");
    row.append(makeElement("dt", "", label));
    row.append(makeElement("dd", "", value));
    list.append(row);
  }
  container.replaceChildren(list);
}

function renderRoute(route) {
  appendStats(dom.routeSummary, [
    ["Distance", `${formatNumber(route.distance_km)} km`],
    ["Driving time", `${formatNumber(route.duration_hours)} h one way`],
  ]);
}

function renderTiming(trip) {
  appendStats(dom.timingSummary, [
    ["From", trip.source_label || "Not returned"],
    ["Departure", trip.start_time || "Not returned"],
    ["Arrival", trip.arrival_time || "Not returned"],
    ["Return", trip.return_time || "Not returned"],
    ["Suggested stay", `${formatNumber(trip.suggested_days, 0)} day(s)`],
    ["Travellers", formatNumber(trip.people, 0)],
  ]);
}

function renderBudget(trip, costs) {
  dom.budgetBanner.classList.remove("is-neutral", "is-within", "is-over");
  dom.budgetBody.replaceChildren();

  const hasBudget =
    typeof trip.budget === "number" && Number.isFinite(trip.budget);

  if (!hasBudget) {
    dom.budgetBanner.classList.add("is-neutral");
    dom.budgetBody.append(
      makeElement(
        "p",
        "budget-highlight",
        formatCurrency(costs.total_estimate),
      ),
    );
    dom.budgetBody.append(
      makeElement(
        "p",
        "",
        "No budget was set. This is the returned total estimate.",
      ),
    );
    return;
  }

  const budget = Number(trip.budget);
  const total = Number(costs.total_estimate);

  if (trip.within_budget === true) {
    dom.budgetBanner.classList.add("is-within");
    dom.budgetBody.append(makeElement("p", "budget-highlight", "Within budget"));
    dom.budgetBody.append(
      makeElement("p", "", `Spare: ${formatCurrency(budget - total)}`),
    );
  } else {
    dom.budgetBanner.classList.add("is-over");
    dom.budgetBody.append(makeElement("p", "budget-highlight", "Over budget"));
    dom.budgetBody.append(
      makeElement("p", "", `Shortfall: ${formatCurrency(total - budget)}`),
    );
    dom.budgetBody.append(
      makeElement(
        "p",
        "",
        `Least possible cost: ${formatCurrency(trip.least_possible_budget)}`,
      ),
    );
  }

  dom.budgetBody.append(
    makeElement("p", "", `Estimated total: ${formatCurrency(total)}`),
  );
}

function renderWarnings(warnings, generation) {
  const messages = Array.isArray(warnings)
    ? warnings.filter(
        (warning) => typeof warning === "string" && warning.trim().length > 0,
      )
    : [];
  const fallback = Boolean(generation && generation.fallback);

  dom.warnings.replaceChildren();

  if (messages.length === 0 && !fallback) {
    dom.warnings.hidden = true;
    return;
  }

  dom.warnings.hidden = false;
  dom.warnings.append(makeElement("h3", "", "Plan notes"));
  dom.warnings.append(
    makeElement(
      "p",
      "",
      fallback
        ? "Some live data was unavailable, so this plan uses fallback data where shown. The plan is still usable."
        : "The planner shared a few notes about this trip.",
    ),
  );

  if (messages.length > 0) {
    const list = makeElement("ul", "");
    for (const message of messages) {
      list.append(makeElement("li", "", message));
    }
    dom.warnings.append(list);
  }
}

function renderAttractions(attractions) {
  const items = Array.isArray(attractions) ? attractions : [];
  dom.attractionsList.replaceChildren();

  if (items.length === 0) {
    const empty = makeElement("li", "attraction-card");
    empty.append(
      makeElement("p", "attraction-description", "No attractions were returned."),
    );
    dom.attractionsList.append(empty);
    return;
  }

  for (const attraction of items) {
    const item = makeElement("li", "attraction-card");
    item.append(
      makeElement("h3", "", attraction.name || "Unnamed place"),
    );

    const hours = Number(attraction.typical_hours);
    const meta = [
      attraction.category,
      Number.isFinite(hours) ? `${formatNumber(hours)} h typical` : "",
    ]
      .filter(Boolean)
      .join(" · ");
    if (meta) {
      item.append(makeElement("p", "attraction-meta", meta));
    }

    if (
      typeof attraction.description === "string" &&
      attraction.description.trim()
    ) {
      item.append(
        makeElement("p", "attraction-description", attraction.description),
      );
    }

    dom.attractionsList.append(item);
  }
}

function renderCosts(costs) {
  dom.costBody.replaceChildren();
  const isOneDayTrip = costs.nights === 0;

  const addRow = (label, value, isTotal = false) => {
    const row = document.createElement("tr");
    if (isTotal) {
      row.className = "is-total";
    }
    row.append(makeElement("td", "cost-label", label));
    row.append(makeElement("td", "cost-value", value));
    dom.costBody.append(row);
  };

  addRow("Distance", `${formatNumber(costs.distance_km)} km`);
  addRow("Fuel used", `${formatNumber(costs.fuel_litres)} L`);
  addRow("Fuel cost", formatCurrency(costs.fuel_cost));
  addRow("Food cost", formatCurrency(costs.food_cost));

  if (!isOneDayTrip) {
    addRow("Hotel cost", formatCurrency(costs.hotel_cost));
  }

  addRow("Subtotal", formatCurrency(costs.total_cost));
  addRow("Fuel cost (rounded)", formatCurrency(costs.fuel_cost_rounded));
  addRow("Food cost (rounded)", formatCurrency(costs.food_cost_rounded));

  if (!isOneDayTrip) {
    addRow("Hotel cost (rounded)", formatCurrency(costs.hotel_cost_rounded));
  }

  addRow(
    `Buffer (${formatPercent(costs.buffer_percent)})`,
    formatCurrency(costs.buffer_cost),
  );
  addRow("Total estimate", formatCurrency(costs.total_estimate), true);
  addRow("Trip days", formatNumber(costs.trip_days, 0));
  addRow("Nights", formatNumber(costs.nights, 0));
  addRow("Travellers", formatNumber(costs.people, 0));

  const detailLabels = {
    meals: "Meals",
    fuel_distance_km: "Fuel distance (km)",
    round_trip: "Round trip",
    fuel_price_per_litre: "Fuel price per litre",
    fuel_kmpl: "Fuel economy (km per litre)",
    food_per_person_per_meal: "Food per person per meal",
    hotel_per_day: "Hotel per night",
  };

  if (costs.details && typeof costs.details === "object") {
    for (const [key, value] of Object.entries(costs.details)) {
      if (key === "nights") {
        continue;
      }
      const label = detailLabels[key] || key.replace(/_/g, " ");
      let display;
      if (key === "round_trip") {
        display = Number(value) === 1 ? "Yes" : "No";
      } else if (typeof value === "number") {
        display = formatNumber(value, 2);
      } else {
        display = String(value);
      }
      addRow(`Detail: ${label}`, display);
    }
  }
}

function isSectionHeading(line) {
  return (
    line.length <= 64 &&
    /^[A-Z][A-Z0-9 &/()'.,:-]{2,}$/.test(line) &&
    !/^[=\-_*]{3,}$/.test(line)
  );
}

function safeLinkTarget(rawTarget) {
  try {
    const url = new URL(rawTarget, window.location.origin);
    if (!["http:", "https:", "mailto:"].includes(url.protocol)) {
      return null;
    }
    return url.href;
  } catch {
    return null;
  }
}

function appendInlineMarkdown(parent, text) {
  const value = String(text ?? "");
  const pattern =
    /(`[^`\n]+`|\[[^\]]+\]\([^)\s]+\)|\*\*[^*\n]+\*\*|~~[^~\n]+~~|\*[^*\n]+\*)/g;
  let lastIndex = 0;

  for (const match of value.matchAll(pattern)) {
    if (match.index > lastIndex) {
      parent.append(document.createTextNode(value.slice(lastIndex, match.index)));
    }

    const token = match[0];
    if (token.startsWith("`")) {
      const code = document.createElement("code");
      code.textContent = token.slice(1, -1);
      parent.append(code);
    } else if (token.startsWith("[")) {
      const link = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(token);
      if (link) {
        const href = safeLinkTarget(link[2]);
        if (href) {
          const anchor = document.createElement("a");
          anchor.href = href;
          anchor.rel = "noreferrer";
          appendInlineMarkdown(anchor, link[1]);
          parent.append(anchor);
        } else {
          appendInlineMarkdown(parent, link[1]);
        }
      } else {
        parent.append(document.createTextNode(token));
      }
    } else if (token.startsWith("**")) {
      const strong = document.createElement("strong");
      appendInlineMarkdown(strong, token.slice(2, -2));
      parent.append(strong);
    } else if (token.startsWith("~~")) {
      const deleted = document.createElement("del");
      appendInlineMarkdown(deleted, token.slice(2, -2));
      parent.append(deleted);
    } else {
      const emphasis = document.createElement("em");
      appendInlineMarkdown(emphasis, token.slice(1, -1));
      parent.append(emphasis);
    }

    lastIndex = match.index + token.length;
  }

  if (lastIndex < value.length) {
    parent.append(document.createTextNode(value.slice(lastIndex)));
  }
}

function splitTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableDivider(line) {
  const cells = splitTableRow(line);
  return (
    cells.length > 1 && cells.every((cell) => /^:?-{3,}:?$/.test(cell))
  );
}

function renderItinerary(text) {
  dom.itinerary.replaceChildren();

  if (typeof text !== "string" || !text.trim()) {
    dom.itinerary.append(
      makeElement("p", "", "No itinerary text was returned for this trip."),
    );
    return;
  }

  let activeList = null;
  let activeListType = "";

  const closeList = () => {
    activeList = null;
    activeListType = "";
  };

  const lines = text.split(/\r?\n/);
  let index = 0;

  while (index < lines.length) {
    const line = lines[index].trim();
    if (!line) {
      closeList();
      index += 1;
      continue;
    }

    if (/^[=\-_*]{3,}$/.test(line)) {
      closeList();
      dom.itinerary.append(document.createElement("hr"));
      index += 1;
      continue;
    }

    if (line.startsWith("```")) {
      closeList();
      const codeLines = [];
      index += 1;
      while (index < lines.length && !lines[index].trim().startsWith("```")) {
        codeLines.push(lines[index]);
        index += 1;
      }
      if (index < lines.length) {
        index += 1;
      }
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      code.textContent = codeLines.join("\n");
      pre.append(code);
      dom.itinerary.append(pre);
      continue;
    }

    const nextLine = lines[index + 1] ? lines[index + 1].trim() : "";
    if (line.startsWith("|") && isTableDivider(nextLine)) {
      closeList();
      const headerCells = splitTableRow(line);
      const table = makeElement("table", "itinerary-table");
      const head = document.createElement("thead");
      const headRow = document.createElement("tr");

      const headerLabels = [];
      for (const cell of headerCells) {
        const th = makeElement("th", "");
        th.scope = "col";
        appendInlineMarkdown(th, cell);
        headerLabels.push(th.textContent.trim());
        headRow.append(th);
      }

      head.append(headRow);
      table.append(head);
      const body = document.createElement("tbody");
      index += 2;

      while (index < lines.length) {
        const rowLine = lines[index].trim();
        if (!rowLine.startsWith("|") || isTableDivider(rowLine)) {
          break;
        }
        const row = document.createElement("tr");
        const cells = splitTableRow(rowLine);
        for (let cellIndex = 0; cellIndex < headerCells.length; cellIndex += 1) {
          const td = makeElement("td", "");
          td.dataset.label = headerLabels[cellIndex] ?? "";
          appendInlineMarkdown(td, cells[cellIndex] ?? "");
          row.append(td);
        }
        body.append(row);
        index += 1;
      }

      table.append(body);
      const wrapper = makeElement("div", "itinerary-table-wrap");
      wrapper.append(table);
      dom.itinerary.append(wrapper);
      continue;
    }

    if (line.startsWith(">")) {
      closeList();
      const quote = document.createElement("blockquote");
      appendInlineMarkdown(quote, line.replace(/^>\s?/, ""));
      dom.itinerary.append(quote);
      index += 1;
      continue;
    }

    const hashHeading = /^(#+)\s*(.*)$/.exec(line);
    if (hashHeading) {
      closeList();
      const label = hashHeading[2].trim();
      if (label) {
        const level = Math.min(6, hashHeading[1].length + 2);
        const heading = makeElement(`h${level}`);
        appendInlineMarkdown(heading, label);
        dom.itinerary.append(heading);
      }
      index += 1;
      continue;
    }

    if (/^Day\s+\d+:$/i.test(line)) {
      closeList();
      const heading = makeElement("h4");
      appendInlineMarkdown(heading, line);
      dom.itinerary.append(heading);
      index += 1;
      continue;
    }

    if (isSectionHeading(line)) {
      closeList();
      const heading = makeElement("h3");
      appendInlineMarkdown(heading, line);
      dom.itinerary.append(heading);
      index += 1;
      continue;
    }

    const listItem = /^(?:[-*+]|\d+[.)])\s+(.*)$/.exec(line);
    if (listItem) {
      const ordered = /^\d/.test(line);
      const nextType = ordered ? "ol" : "ul";
      if (!activeList || activeListType !== nextType) {
        activeList = document.createElement(nextType);
        activeListType = nextType;
        dom.itinerary.append(activeList);
      }
      const item = document.createElement("li");
      appendInlineMarkdown(item, listItem[1]);
      activeList.append(item);
      index += 1;
      continue;
    }

    closeList();
    const paragraph = document.createElement("p");
    appendInlineMarkdown(paragraph, line);
    dom.itinerary.append(paragraph);
    index += 1;
  }
}

function buildPlanMeta(generation, generatedAt) {
  const provider = generation && generation.provider
    ? `Generated with ${generation.provider}`
    : "Generated by the planning service";
  const model =
    generation && generation.model_used ? ` (${generation.model_used})` : "";
  const fallback = generation && generation.fallback
    ? " · fallback data used"
    : "";
  const when = generatedAt ? ` · ${formatDateTime(generatedAt)}` : "";
  return `${provider}${model}${fallback}${when}`;
}

function renderPlan(plan) {
  const safePlan = plan && typeof plan === "object" ? plan : {};
  state.currentPlan = safePlan;
  abortExport({ clearPlan: false });
  const trip =
    safePlan.trip && typeof safePlan.trip === "object" ? safePlan.trip : {};
  const route =
    trip.route && typeof trip.route === "object" ? trip.route : {};
  const costs =
    trip.costs && typeof trip.costs === "object" ? trip.costs : {};
  const generation =
    safePlan.generation && typeof safePlan.generation === "object"
      ? safePlan.generation
      : {};
  const destination =
    trip.destination && typeof trip.destination === "object"
      ? trip.destination
      : {};

  dom.planTitle.textContent = destination.name || "Your trip";
  dom.planMeta.textContent = buildPlanMeta(generation, safePlan.generated_at);
  renderRoute(route);
  renderTiming(trip);
  renderBudget(trip, costs);
  renderWarnings(safePlan.warnings, generation);
  renderAttractions(trip.attractions);
  renderCosts(costs);
  renderItinerary(safePlan.itinerary);
}

dom.form.addEventListener("submit", handleSubmit);
dom.form.addEventListener("input", handleFieldEdit);
dom.form.addEventListener("change", handleFieldEdit);
dom.form.addEventListener("click", handleQuickAction);
dom.cancelRequest.addEventListener("click", cancelPreparation);
dom.retryPlan.addEventListener("click", retryPlan);
dom.startOver.addEventListener("click", () => {
  returnToForm({ message: "Back to your trip details." });
});
dom.newTrip.addEventListener("click", () => {
  returnToForm({
    selectDestination: true,
    message: "Ready for another trip.",
  });
});
if (dom.exportPlan) {
  dom.exportPlan.addEventListener("click", handleExport);
}
if (dom.exportRetry) {
  dom.exportRetry.addEventListener("click", () => {
    hideExportError();
    handleExport();
  });
}
if (dom.exportPrint) {
  dom.exportPrint.addEventListener("click", () => {
    hideExportError();
    announceExport("Opening the print dialog.");
    printPlan();
  });
}
window.addEventListener("pagehide", () => {
  invalidateRequest();
});

setPhrase(STAGES[0] ? STAGES[0].phrase : "Building your route");
