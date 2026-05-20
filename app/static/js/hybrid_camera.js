/**
 * EcoVision AI — monitor híbrido YOLO + Keras.
 * Dibuja bounding boxes en overlay y muestra confianza YOLO/Keras combinada.
 */
(() => {
  const cfg = window.ECO_HYBRID || {};
  const video = document.getElementById("webcam");
  const canvas = document.getElementById("capture-canvas");
  const overlay = document.getElementById("overlay-canvas");
  const ctx = canvas?.getContext("2d");
  const octx = overlay?.getContext("2d");

  const btnStarts = [
    ...new Set([
      ...document.querySelectorAll("[data-camera-start]"),
      document.getElementById("btn-start"),
      document.getElementById("btn-start-overlay"),
    ]),
  ].filter(Boolean);
  const btnStop = document.getElementById("btn-stop");
  const idleOverlay = document.getElementById("idle-overlay");
  const errBox = document.getElementById("camera-error");

  const statusDot = document.getElementById("status-dot");
  const statusText = document.getElementById("status-text");
  const resultLabel = document.getElementById("result-label");
  const resultSub = document.getElementById("result-sub");
  const resultEmoji = document.getElementById("result-emoji");
  const confValue = document.getElementById("conf-value");
  const confBar = document.getElementById("conf-bar");
  const yoloLabel = document.getElementById("yolo-label");
  const yoloConf = document.getElementById("yolo-conf");
  const kerasLabel = document.getElementById("keras-label");
  const kerasConf = document.getElementById("keras-conf");
  const detCount = document.getElementById("det-count");
  const detectionsList = document.getElementById("detections-list");
  const pipelineMode = document.getElementById("pipeline-mode");
  const latencyMs = document.getElementById("latency-ms");
  const saveStatus = document.getElementById("save-status");
  const analyzeFps = document.getElementById("analyze-fps");
  const mockBanner = document.getElementById("mock-banner");
  const modePill = document.getElementById("mode-pill");

  if (!video || !canvas || !overlay || btnStarts.length === 0) return;

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const intervalMs = cfg.intervalMs || 1100;
  const frameQuality = cfg.frameQuality ?? 0.65;
  const maxFrameWidth = cfg.maxFrameWidth || 640;

  let stream = null;
  let predictTimer = null;
  let inFlight = false;
  let lastTick = 0;
  let fpsSamples = [];

  const COLORS = ["#22d3ee", "#34d399", "#a78bfa", "#fbbf24", "#f472b6"];

  const setStatus = (state, text) => {
    const colors = {
      idle: "bg-gray-500",
      live: "bg-cyan-400 animate-pulse",
      busy: "bg-amber-400",
      error: "bg-red-500",
    };
    statusDot.className = `h-2 w-2 rounded-full ${colors[state] || colors.idle}`;
    statusText.textContent = text;
  };

  const showCameraError = (msg) => {
    errBox.textContent = msg;
    errBox.classList.remove("hidden");
    errBox.classList.add("flex");
    setStatus("error", "Error de cámara");
  };

  const hideCameraError = () => {
    errBox.classList.add("hidden");
    errBox.classList.remove("flex");
  };

  const captureFrameDataUrl = () => {
    const vw = video.videoWidth;
    const vh = video.videoHeight;
    if (!vw || !vh) return null;

    let w = vw;
    let h = vh;
    if (w > maxFrameWidth) {
      h = Math.round((h * maxFrameWidth) / w);
      w = maxFrameWidth;
    }
    canvas.width = w;
    canvas.height = h;
    ctx.drawImage(video, 0, 0, w, h);
    return canvas.toDataURL("image/jpeg", frameQuality);
  };

  const clearOverlay = () => {
    if (!octx || !overlay) return;
    octx.clearRect(0, 0, overlay.width, overlay.height);
  };

  const drawDetections = (detections) => {
    if (!octx || !overlay || !video.videoWidth) return;
    overlay.width = video.clientWidth;
    overlay.height = video.clientHeight;
    clearOverlay();

    (detections || []).forEach((det, i) => {
      const b = det.bbox;
      if (!b) return;
      const x = b.x * overlay.width;
      const y = b.y * overlay.height;
      const w = b.w * overlay.width;
      const h = b.h * overlay.height;
      const color = COLORS[i % COLORS.length];

      octx.strokeStyle = color;
      octx.lineWidth = 2;
      octx.strokeRect(x, y, w, h);

      const label = `${det.categoria || "?"} ${det.confianza ?? 0}%`;
      octx.font = "12px Inter, sans-serif";
      const tw = octx.measureText(label).width + 8;
      octx.fillStyle = "rgba(0,0,0,0.75)";
      octx.fillRect(x, Math.max(0, y - 20), tw, 20);
      octx.fillStyle = color;
      octx.fillText(label, x + 4, Math.max(14, y - 6));
    });
  };

  const updateDetectionsList = (detections) => {
    detectionsList.innerHTML = "";
    if (!detections?.length) {
      detectionsList.innerHTML = '<li class="text-gray-600">Sin objetos</li>';
      return;
    }
    detections.forEach((d) => {
      const li = document.createElement("li");
      li.className = "flex justify-between rounded-lg bg-black/25 px-2 py-1.5";
      li.innerHTML = `<span>${d.categoria} <span class="text-gray-600">(${d.yolo_label})</span></span><span class="text-eco-400">${d.confianza}%</span>`;
      detectionsList.appendChild(li);
    });
  };

  const applyPrediction = (data) => {
    resultLabel.textContent = data.categoria || "—";
    resultEmoji.textContent = data.emoji || "♻️";
    resultSub.textContent = data.uncertain
      ? "Confianza baja — acerca el objeto"
      : `${data.detection_count || 0} objeto(s) en escena`;

    confValue.textContent = `${data.confianza ?? 0}%`;
    confBar.style.width = `${Math.min(100, data.confianza ?? 0)}%`;

    const primary = (data.detections || [])[0];
    if (primary) {
      yoloLabel.textContent = primary.yolo_label || "—";
      yoloConf.textContent = `${primary.yolo_confianza ?? 0}%`;
      kerasLabel.textContent = primary.categoria || "—";
      kerasConf.textContent = `${primary.confianza_keras ?? 0}%`;
    }

    detCount.textContent = `${data.detection_count || 0} objeto(s) detectados`;
    pipelineMode.textContent = data.mode || "—";
    if (modePill) modePill.textContent = data.mode === "hybrid" ? "YOLO + Keras" : data.mode || "IA";

    mockBanner.classList.toggle("hidden", !data.mock && !data.keras_mock);
    if (data.mock || data.keras_mock) {
      mockBanner.textContent =
        "Modelo Keras en demo — coloca modelo_residuos.keras en ai_models/";
    }

    drawDetections(data.detections);
    updateDetectionsList(data.detections);
    latencyMs.textContent = data.latency_ms != null ? `${data.latency_ms} ms` : "—";

    if (data.saved) {
      saveStatus.textContent = "guardado ✓";
      saveStatus.classList.add("text-eco-400");
    }
  };

  const predictOnce = async () => {
    if (inFlight || !stream) return;
    const frame = captureFrameDataUrl();
    if (!frame) return;

    inFlight = true;
    setStatus("busy", "Analizando…");

    try {
      const res = await fetch(cfg.predictUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ frame, save: true }),
        credentials: "same-origin",
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Error de predicción");

      applyPrediction(data);
      setStatus("live", "Monitor activo");

      const now = performance.now();
      if (lastTick) {
        fpsSamples.push(1000 / (now - lastTick));
        if (fpsSamples.length > 8) fpsSamples.shift();
        analyzeFps.textContent = (
          fpsSamples.reduce((a, b) => a + b, 0) / fpsSamples.length
        ).toFixed(1);
      }
      lastTick = now;
    } catch (err) {
      setStatus("error", "Error IA");
      resultSub.textContent = err.message || "Error al analizar frame";
    } finally {
      inFlight = false;
    }
  };

  const startPredictLoop = () => {
    if (predictTimer) clearInterval(predictTimer);
    predictTimer = setInterval(predictOnce, intervalMs);
    predictOnce();
  };

  const stopCamera = () => {
    if (predictTimer) {
      clearInterval(predictTimer);
      predictTimer = null;
    }
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    video.srcObject = null;
    clearOverlay();
    btnStarts.forEach((b) => { b.disabled = false; });
    if (btnStop) btnStop.disabled = true;
    if (idleOverlay) idleOverlay.classList.remove("hidden");
    setStatus("idle", "Detenido");
  };

  const startCamera = async () => {
    hideCameraError();
    if (!navigator.mediaDevices?.getUserMedia) {
      showCameraError("Tu navegador no soporta acceso a la cámara.");
      return;
    }

    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      video.srcObject = stream;
      await video.play();
      btnStarts.forEach((b) => { b.disabled = true; });
      if (btnStop) btnStop.disabled = false;
      if (idleOverlay) idleOverlay.classList.add("hidden");
      setStatus("live", "Monitor activo");
      startPredictLoop();
    } catch (err) {
      const name = err.name || "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        showCameraError("Permiso de cámara denegado.");
      } else if (name === "NotFoundError") {
        showCameraError("No se encontró cámara.");
      } else {
        showCameraError("No se pudo iniciar la cámara: " + (err.message || "error"));
      }
      stopCamera();
    }
  };

  const fetchStatus = async () => {
    try {
      const res = await fetch(cfg.statusUrl, { credentials: "same-origin" });
      const data = await res.json();
      if (data.keras_mock) {
        mockBanner.classList.remove("hidden");
        mockBanner.textContent =
          "Keras en modo demo. YOLO: " + (data.yolo_ready ? "listo" : "no disponible");
      } else if (data.system_status === "ready") {
        setStatus("idle", "Listo");
      }
    } catch {
      setStatus("idle", "Listo");
    }
  };

  btnStarts.forEach((b) => b.addEventListener("click", startCamera));
  if (btnStop) btnStop.addEventListener("click", stopCamera);
  window.addEventListener("beforeunload", stopCamera);
  window.addEventListener("resize", () => clearOverlay());

  fetchStatus();
})();
