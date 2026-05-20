document.addEventListener("DOMContentLoaded", () => {
  const dropZone = document.getElementById("drop-zone");
  const input = document.getElementById("image-input");
  const preview = document.getElementById("preview");
  const submitBtn = document.getElementById("submit-btn");
  const form = document.getElementById("upload-form");

  if (!dropZone || !input) return;

  const setFile = (file) => {
    if (!file || !file.type.startsWith("image/")) return;
    input.files = new DataTransfer().files;
    const dt = new DataTransfer();
    dt.items.add(file);
    input.files = dt.files;
    preview.src = URL.createObjectURL(file);
    preview.classList.remove("hidden");
    submitBtn.disabled = false;
  };

  dropZone.addEventListener("click", () => input.click());
  input.addEventListener("change", () => setFile(input.files[0]));

  ["dragenter", "dragover"].forEach((ev) => {
    dropZone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropZone.classList.add("border-eco-400");
    });
  });

  ["dragleave", "drop"].forEach((ev) => {
    dropZone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropZone.classList.remove("border-eco-400");
    });
  });

  dropZone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    setFile(file);
  });

  form.addEventListener("submit", () => {
    submitBtn.disabled = true;
    submitBtn.textContent = "Analizando...";
  });
});
