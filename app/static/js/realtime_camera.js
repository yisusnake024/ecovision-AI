/**
 * EcoVision AI — detección en tiempo real vía webcam.
 * Flujo: getUserMedia → canvas (JPEG) → POST /realtime/api/predict → UI
 */
(() => {
  const cfg = window.ECO_REALTIME || {};
  const video = document.getElementById("webcam");
  const canvas = document.getElementById("capture-canvas");
  const ctx = canvas?.getContext("2d");

  const btnStarts = [
    ...new Set([
      ...document.querySelectorAll("[data-camera-start]"),
      document.getElementById("btn-start"),
      document.getElementById("btn-start-overlay"),
    ]),
  ].filter(Boolean);
  const btnStops = [document.getElementById("btn-stop")].filter(Boolean);
  const idleOverlay = document.getElementById("camera-idle-overlay");
  const errBox = document.getElementById("camera-error");

  const statusDot = document.getElementById("status-dot");
  const statusText = document.getElementById("status-text");
  const resultLabel = document.getElementById("result-label");
  const resultSub = document.getElementById("result-sub");
  const resultEmoji = document.getElementById("result-emoji");
  const confValue = document.getElementById("conf-value");
  const confBar = document.getElementById("conf-bar");
  const resultHint = document.getElementById("result-hint");
  const mockBanner = document.getElementById("mock-banner");
  const topKList = document.getElementById("top-k-list");
  const latencyMs = document.getElementById("latency-ms");
  const saveStatus = document.getElementById("save-status");
  const analyzeFps = document.getElementById("analyze-fps");
  const resultCard = document.getElementById("result-card");

  if (!video || !canvas || btnStarts.length === 0) return;

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const intervalMs = cfg.intervalMs || 900;
  const frameQuality = cfg.frameQuality ?? 0.65;
  const maxFrameWidth = cfg.maxFrameWidth || 640;

  let stream = null;
  let predictTimer = null;
  let inFlight = false;
  let lastTick = 0;
  let fpsSamples = [];

  const setStatus = (state, text) => {
    const colors = {
      idle: "bg-gray-500",
      live: "bg-emerald-400 animate-pulse",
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

  const updateTopK = (items) => {
    topKList.innerHTML = "";
    if (!items?.length) {
      topKList.innerHTML = '<li class="text-gray-600">—</li>';
      return;
    }
    items.forEach((item) => {
      const li = document.createElement("li");
      li.className = "flex justify-between rounded-lg bg-black/20 px-3 py-2";
      li.innerHTML = `<span class="text-gray-200">${item.name}</span><span class="text-eco-400">${item.confianza}%</span>`;
      topKList.appendChild(li);
    });
  };

  const applyPrediction = (data) => {
    resultLabel.textContent = data.categoria || "—";
    resultEmoji.textContent = data.emoji || "♻️";
    resultSub.textContent = data.uncertain ? "Confianza baja — acerca el objeto" : "Clasificación en vivo";
    confValue.textContent = `${data.confianza ?? 0}%`;
    confBar.style.width = `${Math.min(100, data.confianza ?? 0)}%`;

    resultHint.classList.toggle("hidden", !data.uncertain);
    if (data.uncertain) {
      resultHint.textContent =
        "Ilumina bien el residuo y centra el encuadre. Revisa el Top 3 si hay duda.";
    }

    mockBanner.classList.toggle("hidden", !data.mock);
    if (data.mock) {
      mockBanner.textContent = "Modelo no cargado: modo demostración.";
    }

    if (data.resolver_note === "glass_plastic") {
      resultHint.classList.remove("hidden");
      resultHint.textContent =
        "Ajuste vidrio/plástico aplicado (materiales transparentes).";
    }

    updateTopK(data.top_k);
    latencyMs.textContent = data.latency_ms != null ? `${data.latency_ms} ms` : "—";

    if (data.saved) {
      saveStatus.textContent = "guardado en historial ✓";
      saveStatus.classList.add("text-eco-400");
    }

    resultCard.classList.add("ring-1", "ring-eco-500/40");
    setTimeout(() => resultCard.classList.remove("ring-1", "ring-eco-500/40"), 400);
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
      if (!res.ok) {
        throw new Error(data.error || "Error de predicción");
      }

      applyPrediction(data);
      setStatus("live", "En vivo");

      const now = performance.now();
      if (lastTick) {
        fpsSamples.push(1000 / (now - lastTick));
        if (fpsSamples.length > 8) fpsSamples.shift();
        const avg = fpsSamples.reduce((a, b) => a + b, 0) / fpsSamples.length;
        analyzeFps.textContent = avg.toFixed(1);
      }
      lastTick = now;
    } catch (err) {
      setStatus("error", "Sin conexión");
      resultSub.textContent = err.message || "Error al analizar frame";
    } finally {
      inFlight = false;
    }
  };

  const startPredictLoop = () => {
    stopPredictLoop();
    predictTimer = setInterval(predictOnce, intervalMs);
    predictOnce();
  };

  const stopPredictLoop = () => {
    if (predictTimer) {
      clearInterval(predictTimer);
      predictTimer = null;
    }
  };

  const stopCamera = () => {
    stopPredictLoop();
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    video.srcObject = null;
    btnStarts.forEach((b) => { b.disabled = false; });
    btnStops.forEach((b) => { b.disabled = true; });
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
      btnStops.forEach((b) => { b.disabled = false; });
      if (idleOverlay) idleOverlay.classList.add("hidden");
      setStatus("live", "En vivo");
      startPredictLoop();
    } catch (err) {
      const name = err.name || "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        showCameraError("Permiso de cámara denegado. Actívalo en la configuración del navegador.");
      } else if (name === "NotFoundError") {
        showCameraError("No se encontró ninguna cámara conectada.");
      } else {
        showCameraError("No se pudo iniciar la cámara: " + (err.message || "error desconocido"));
      }
      stopCamera();
    }
  };

  const fetchStatus = async () => {
    try {
      const res = await fetch(cfg.statusUrl, { credentials: "same-origin" });
      const data = await res.json();
      if (data.mock) {
        mockBanner.classList.remove("hidden");
        mockBanner.textContent = "Modelo IA en modo demo — coloca modelo_residuos.keras en ai_models/";
      } else if (data.system_status === "ready") {
        setStatus("idle", "Listo");
        resultSub.textContent = "Pulsa Iniciar cámara";
      }
    } catch {
      setStatus("idle", "Listo");
    }
  };

  btnStarts.forEach((b) => b.addEventListener("click", startCamera));
  btnStops.forEach((b) => b.addEventListener("click", stopCamera));
  window.addEventListener("beforeunload", stopCamera);

  fetchStatus();
})();
