(() => {
  const motion = window.matchMedia("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)");
  const hero = document.getElementById("dashboard-hero");
  const spotlights = [
    {surface: document, light: document.getElementById("night-spotlight")},
    {surface: hero, light: document.getElementById("hero-spotlight")},
  ];

  for (const {surface, light} of spotlights) {
    let frame = 0;
    let point;

    const hide = () => {
      if (frame) cancelAnimationFrame(frame);
      frame = 0;
      light.classList.remove("is-lit");
    };

    surface.addEventListener("pointermove", event => {
      if (!motion.matches || event.pointerType === "touch") return;
      point = {x: event.clientX, y: event.clientY};
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        const bounds = light.getBoundingClientRect();
        light.style.setProperty("--light-x", (point.x - bounds.left) + "px");
        light.style.setProperty("--light-y", (point.y - bounds.top) + "px");
        light.classList.add("is-lit");
      });
    }, {passive: true});

    if (surface === document) {
      document.documentElement.addEventListener("pointerleave", hide);
    } else {
      surface.addEventListener("pointerleave", hide);
    }
    window.addEventListener("blur", hide);
    motion.addEventListener("change", hide);
  }
})();
