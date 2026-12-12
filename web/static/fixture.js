"use strict";

const form = document.querySelector("#fixture-form");
const controls = document.querySelector("#interaction");
const owner = document.querySelector("#owner");
const referenceState = document.querySelector("#reference-state");
const file = document.querySelector("#image");
const preview = document.querySelector("#preview");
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

function dismissError() {
  feedback.textContent = "";
  file?.removeAttribute("aria-invalid");
}

function showError(message, imageInvalid = false) {
  if (imageInvalid && mode === "file") file.setAttribute("aria-invalid", "true");
  feedback.textContent = message;
  feedback.focus();
}

function update() {
  const refsMissing = referenceState && owner.value !== "fixture-demo";
  const hasCandidate = mode === "file" ? Boolean(candidate) : ink;
  submit.disabled = busy || !hasCandidate || refsMissing || !form.checkValidity();
  clear.disabled = busy || (!hasCandidate && !file?.value);
  const required = referenceState?.dataset.required;
  if (referenceState) {
    referenceState.textContent = refsMissing
      ? `0/${required} referencias de fixture. Elige el titular de prueba completo para validar.`
      : `${required}/${required} referencias de fixture; no son imágenes reales.`;
  }
  progress.textContent = busy ? "Validando imagen…" : submit.disabled
    ? "Completa los campos y aporta un trazo para continuar."
    : "Imagen lista para validar.";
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
  update();
});
form.addEventListener("input", event => {
  if (event.target !== file) {
    dismissError();
    update();
  }
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled || busy) return;
  const data = new FormData(form);
  if (!file) data.set("actor_id", owner.value);
  busy = true;
  dismissError();
  controls.disabled = true;
  update();
  let result;
  try {
    const image = mode === "file" ? candidate : await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
    if (!image) throw new Error("No image");
    data.set("image", image, "fixture-input");
    const response = await fetch(form.action, { method: "POST", body: data, signal: AbortSignal.timeout(12000) });
    result = await response.json();
  } catch {
    result = { message: "No se pudo validar la imagen. Revisa que el servidor local esté activo e inténtalo de nuevo." };
  } finally {
    busy = false;
    controls.disabled = false;
    update();
  }
  showError(result.message || "El fixture no está disponible.", result.error_code === "invalid_image");
});

resetCanvas();
update();
