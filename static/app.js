// Small enhancement: highlight the active navigation link.
document.querySelectorAll(".topbar nav a").forEach(link => {
  if (link.href === window.location.href) link.classList.add("active");
});
