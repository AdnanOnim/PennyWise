// mobile sidebar
document.addEventListener("click", (event) => {
  if (event.target.closest("[data-open-sidebar]")) {
    document.body.classList.add("sidebar-open");
  } else if (event.target.closest("[data-close-sidebar]")) {
    document.body.classList.remove("sidebar-open");
  }
});

// confirm before submitting forms that have data-confirm (delete buttons)
document.addEventListener("submit", (event) => {
  const message = event.target.dataset.confirm;
  if (message && !window.confirm(message)) event.preventDefault();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") document.body.classList.remove("sidebar-open");
});
