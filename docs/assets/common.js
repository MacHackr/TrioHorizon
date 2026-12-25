"use strict";

// A direct link must not show the static fallback case while the data bundle is loading.
// Without scripts the labelled fallback remains accessible.
if (new URLSearchParams(location.search).has("fall")) {
  document.documentElement.classList.add("pending-case");
}

document.addEventListener("DOMContentLoaded", () => {
  document.documentElement.classList.remove("pending-case");
  const button = document.querySelector(".menu-button");
  const mast = document.querySelector(".masthead");
  const links = Array.from(document.querySelectorAll("#nav a"));
  document.documentElement.classList.add("js");

  const open = () => button.getAttribute("aria-expanded") === "true";
  function close(returnFocus = false) {
    button.setAttribute("aria-expanded", "false");
    if (returnFocus) button.focus();
  }
  button.addEventListener("click", () => button.setAttribute("aria-expanded", String(!open())));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && open()) close(true);
  });
  document.addEventListener("pointerdown", event => {
    if (!mast.contains(event.target) && open()) close();
  });
  document.addEventListener("focusin", event => {
    if (!mast.contains(event.target) && open()) close();
  });
  mast.querySelectorAll("a").forEach(link => link.addEventListener("click", () => close()));
  new ResizeObserver(() => {
    if (!button.getClientRects().length) close();
  }).observe(button);

  // Keep the native picker and its accessible value. Let long selections wrap
  // visually, including when a reader doubles the default font size.
  document.querySelectorAll(".select select").forEach(field => {
    const value = document.createElement("span");
    value.className = "selected-value";
    value.setAttribute("aria-hidden", "true");
    field.after(value);
    field.classList.add("mirrored");
    const reflect = () => { value.textContent = field.selectedOptions[0]?.label || ""; };
    field.addEventListener("input", reflect);
    field.addEventListener("change", reflect);
    addEventListener("pageshow", reflect);
    reflect();
  });

  const targets = links.filter(link => link.getAttribute("href").startsWith("#"))
    .map(link => [link, document.getElementById(link.hash.slice(1))]);
  if (targets.length) {
    const update = () => {
      const current = targets.filter(([, target]) =>
        target.getBoundingClientRect().top <= mast.offsetHeight + 70).pop();
      for (const [link] of targets) {
        if (link === current?.[0]) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      }
    };
    addEventListener("scroll", update, { passive: true });
    addEventListener("resize", update);
    update();
  }
});
