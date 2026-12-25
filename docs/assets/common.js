"use strict";

(() => {
  const button = document.querySelector(".menu-button");
  const mast = document.querySelector(".masthead");
  const links = Array.from(document.querySelectorAll("#nav a"));
  const small = window.matchMedia("(max-width: 940px)");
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
  small.addEventListener("change", () => close());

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
})();
