document.addEventListener("DOMContentLoaded", () => {
  const flashes = document.querySelectorAll(".fixed.right-4 > div");
  flashes.forEach((el) => {
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.4s";
      setTimeout(() => el.remove(), 400);
    }, 5000);
  });
});
