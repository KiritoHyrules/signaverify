"use strict";

const form = document.querySelector("#fixture-form");
const controls = document.querySelector("#interaction");
const owner = document.querySelector("#owner");
const referenceState = document.querySelector("#reference-state");
const file = document.querySelector("#image");
const preview = document.querySelector("#preview");
const actor = document.querySelector("#actor");
const reference = document.querySelector("#reference");
const refsStatus = document.querySelector("#capture-references");
const referencePicture = document.querySelector("#reference-picture");
const saved = document.querySelector("#saved");
const verification = document.querySelector("#verification-result");
const canvas = document.querySelector("#drawing");
const pen = canvas.getContext("2d");
const clear = document.querySelector("#clear");
const submit = document.querySelector("#submit");
const progress = document.querySelector("#progress");
const feedback = document.querySelector("#feedback");
const maxBytes = Number(form.dataset.maxBytes);
let mode = file ? "file" : "canvas";
let candidate = null;
let previewUrl = null;
let pointer = null;
let lastPoint = null;
let ink = false;
let busy = false;
let catalogueRevision = 0;

function dismissError() {
  feedback.textContent = "";
  file?.removeAttribute("aria-invalid");
  if (verification) verification.hidden = true;
}

function showError(message, imageInvalid = false) {
  if (imageInvalid && mode === "file") file.setAttribute("aria-invalid", "true");
  feedback.textContent = message;
  feedback.focus();
}

function update() {
  const selected = referenceState ? owner.selectedOptions[0] : null;
  const count = Number(selected?.dataset.count ?? 0);
  const required = Number(referenceState?.dataset.required ?? 0);
  const refsMissing = (referenceState && count < required) || (reference && !reference.value);
  const sameActor = actor && actor.value.toLowerCase() === owner.value.toLowerCase();
  const hasCandidate = mode === "file" ? Boolean(candidate) : ink;
  submit.disabled = busy || !hasCandidate || refsMissing || sameActor || !form.checkValidity();
  clear.disabled = busy || (!hasCandidate && !file?.value);
  if (referenceState) {
    const kind = selected?.hasAttribute("data-fixture") ? " de fixture (simuladas)" : " autorizadas";
    referenceState.textContent = `${count}/${required} referencias${kind}.`
      + (refsMissing ? " Elige un titular con suficientes referencias." : "");
  }
  progress.textContent = busy ? (file ? "Validando imagen…" : "Guardando captura…") : submit.disabled
    ? "Completa los campos y aporta un trazo para continuar."
    : (file ? "Imagen lista para validar." : "Trazo listo para guardar.");
}

function showVerification(result) {
  document.querySelector("#experimental-decision").textContent = result.decision === 1
    ? "Aceptada experimentalmente" : "No aceptada experimentalmente";
  document.querySelector("#baseline-score").textContent = String(result.baseline_score);
  document.querySelector("#model-score").textContent = String(result.model_score);
  document.querySelector("#decision-threshold").textContent = String(result.threshold);
  const warning = document.querySelector("#quality-warning");
  warning.textContent = result.quality_warning ?? "";
  warning.hidden = !result.quality_warning;
  const features = document.querySelector("#feature-values");
  features.replaceChildren(...Object.entries(result.features).map(([key, value]) => {
    const row = document.createElement("div");
    const name = document.createElement("dt");
    const number = document.createElement("dd");
    name.textContent = key;
    number.textContent = String(value);
    row.append(name, number);
    return row;
  }));
  verification.hidden = false;
  verification.focus();
}

function showReference() {
  if (!reference) return;
  referencePicture.hidden = true;
  referencePicture.removeAttribute("src");
  if (reference.value) {
    referencePicture.src = `${form.dataset.referencesUrl}/${encodeURIComponent(reference.value)}`;
    referencePicture.hidden = false;
  }
}

function clearReferences() {
  ++catalogueRevision;
  if (reference) reference.replaceChildren(new Option("Selecciona una referencia", ""));
  showReference();
  refsStatus.textContent = "Consulta las referencias experimentales del alias indicado.";
}

async function loadReferences() {
  clearReferences();
  const revision = catalogueRevision;
  if (!owner.value || !owner.validity.valid) return;
  refsStatus.textContent = "Consultando referencias locales…";
  const endpoint = new URL(form.dataset.referencesUrl, location.href);
  endpoint.searchParams.set("owner_id", owner.value);
  try {
    const response = await fetch(endpoint, { signal: AbortSignal.timeout(12000) });
    const data = await response.json();
    if (revision !== catalogueRevision) return;
    if (!response.ok || !Array.isArray(data.references)) throw new Error("References unavailable");
    const ids = data.references;
    refsStatus.textContent = `${ids.length}/${form.dataset.requiredRefs} referencias genuinas guardadas.`;
    if (reference) {
      if (!ids.length) refsStatus.textContent += " Registra una referencia consentida antes de imitar.";
      for (const [index, id] of ids.entries()) reference.add(new Option(`Referencia ${index + 1}`, id));
    }
  } catch {
    if (revision === catalogueRevision) refsStatus.textContent = "No se pudieron consultar las referencias locales. Puedes reintentar.";
  }
  update();
}

function resetPreview() {
  if (!file) return;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = null;
  candidate = null;
  preview.removeAttribute("src");
  preview.hidden = true;
}

function resetCanvas() {
  pen.fillStyle = "#fff";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.strokeStyle = "#172c4c";
  pen.lineWidth = 5;
  pen.lineCap = "round";
  pointer = null;
  lastPoint = null;
  ink = false;
}

function point(event) {
  const box = canvas.getBoundingClientRect();
  return [
    (event.clientX - box.left) * canvas.width / box.width,
    (event.clientY - box.top) * canvas.height / box.height,
  ];
}

canvas.addEventListener("pointerdown", event => {
  if (busy || pointer !== null || event.button !== 0) return;
  dismissError();
  if (saved) saved.hidden = true;
  pointer = event.pointerId;
  canvas.setPointerCapture(pointer);
  lastPoint = point(event);
});
canvas.addEventListener("pointermove", event => {
  if (event.pointerId !== pointer) return;
  const nextPoint = point(event);
  pen.beginPath();
  pen.moveTo(...lastPoint);
  pen.lineTo(...nextPoint);
  pen.stroke();
  lastPoint = nextPoint;
  if (!ink) {
    ink = true;
    update();
  }
});
for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
  canvas.addEventListener(event, e => {
    if (pointer !== e.pointerId) return;
    pointer = null;
    lastPoint = null;
  });
}

if (file) {
  const useFile = document.querySelector("#use-file");
  const useCanvas = document.querySelector("#use-canvas");
  document.querySelector("#source-picker").hidden = false;
  function selectMode(next) {
    mode = next;
    const uploading = mode === "file";
    document.querySelector("#file-source").hidden = !uploading;
    document.querySelector("#canvas-source").hidden = uploading;
    useFile.setAttribute("aria-pressed", String(uploading));
    useCanvas.setAttribute("aria-pressed", String(!uploading));
    dismissError();
    update();
  }
  useFile.addEventListener("click", () => selectMode("file"));
  useCanvas.addEventListener("click", () => selectMode("canvas"));
  file.addEventListener("change", () => {
    dismissError();
    resetPreview();
    const selected = file.files[0];
    if (selected && selected.size > 0 && selected.size <= maxBytes
        && ["image/png", "image/jpeg"].includes(selected.type)) {
      candidate = selected;
      previewUrl = URL.createObjectURL(candidate);
      preview.src = previewUrl;
      preview.hidden = false;
    } else if (selected) {
      showError("Elige un PNG/JPG no vacío y dentro del límite indicado.", true);
    }
    update();
  });
  preview.addEventListener("error", () => {
    if (!candidate) return;
    resetPreview();
    showError("No se pudo abrir la imagen. Elige otro PNG/JPG.", true);
    update();
  });
} else {
  owner.addEventListener("input", clearReferences);
  owner.addEventListener("change", loadReferences);
  document.querySelector("#refresh-references").addEventListener("click", loadReferences);
  document.querySelector("#record-another").addEventListener("click", () => {
    saved.hidden = true;
    form.elements.consent.focus();
  });
  if (reference) {
    reference.addEventListener("change", showReference);
    referencePicture.addEventListener("error", () => {
      referencePicture.hidden = true;
      reference.value = "";
      refsStatus.textContent = "La referencia ya no está disponible. Vuelve a consultar.";
      update();
    });
  }
}

clear.addEventListener("click", () => {
  if (mode === "file") {
    file.value = "";
    resetPreview();
    file.focus();
  } else {
    resetCanvas();
  }
  dismissError();
  if (saved) saved.hidden = true;
  update();
});
form.addEventListener("input", event => {
  if (event.target !== file) {
    dismissError();
    if (saved) saved.hidden = true;
    update();
  }
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled || busy) return;
  const data = new FormData(form);
  if (!file && !actor) data.set("actor_id", owner.value);
  busy = true;
  dismissError();
  controls.disabled = true;
  update();
  let result, status;
  try {
    const image = mode === "file" ? candidate : await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
    if (!image) throw new Error("No image");
    data.set("image", image, "input.png");
    const response = await fetch(form.action, { method: "POST", body: data,
      signal: AbortSignal.timeout(file ? 60000 : 12000) });
    status = response.status;
    result = await response.json();
  } catch {
    result = { message: file
      ? "No se pudo validar la imagen. Revisa el servidor local e inténtalo de nuevo."
      : "No se recibió confirmación. Consulta las referencias locales antes de volver a guardar." };
  } finally {
    busy = false;
    controls.disabled = false;
    update();
  }
  if (verification && status === 200 && result.status === "experimental") {
    showVerification(result);
    return;
  }
  if (!file && status === 201 && result.local_saved === true && result.cloud_status === "local_only") {
    resetCanvas();
    form.elements.consent.checked = false;
    update();
    document.querySelector("#saved-id").textContent = result.id_firma;
    saved.hidden = false;
    saved.focus();
    if (!reference) loadReferences();
    return;
  }
  showError(result.message || "La operación no está disponible.", result.error_code === "invalid_image");
});

resetCanvas();
update();
