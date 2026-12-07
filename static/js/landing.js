/* Mr.CODE Portal — Landing Hero Tech Motion & Low-Opacity Tech Network */

(function () {
  "use strict";

  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  function initTechPhraseMotion() {
    const target = document.getElementById("heroTechWord");
    if (!target) {
      return;
    }

    const rawPhrases = target.dataset.phrases || "";
    const phrases = rawPhrases
      .split("|")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!phrases.length) {
      return;
    }

    if (prefersReducedMotion) {
      target.textContent = phrases[0];
      return;
    }

    let phraseIndex = 0;

    function cycleNext() {
      target.classList.remove("is-entering");
      target.classList.add("is-exiting");

      window.setTimeout(() => {
        phraseIndex = (phraseIndex + 1) % phrases.length;
        target.textContent = phrases[phraseIndex];
        target.classList.remove("is-exiting");
        // Force reflow to restart CSS reveal cleanly
        void target.offsetWidth;
        target.classList.add("is-entering");

        window.setTimeout(cycleNext, 2500);
      }, 300);
    }

    window.setTimeout(cycleNext, 2100);
  }

  function initTechNetworkCanvas() {
    const canvas = document.getElementById("techNetworkCanvas");
    if (!canvas) {
      return;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      return;
    }

    let width = 0;
    let height = 0;
    let nodes = [];
    let animationId = null;

    function resize() {
      const parent = canvas.parentElement;
      if (!parent) {
        return;
      }
      width = parent.clientWidth;
      height = parent.clientHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const count = Math.max(18, Math.min(42, Math.floor((width * height) / 24000)));
      nodes = Array.from({ length: count }, (_, idx) => {
        const mod = idx % 6;
        const colorType = mod === 0 ? "red" : mod % 2 === 0 ? "green" : "blue";
        return {
          x: Math.random() * width,
          y: Math.random() * height,
          vx: (Math.random() - 0.5) * 0.35,
          vy: (Math.random() - 0.5) * 0.35,
          r: Math.random() * 2 + 1.5,
          colorType,
        };
      });
    }

    function strokeColorFor(type, alpha) {
      if (type === "green") return `rgba(16, 185, 129, ${alpha})`;
      if (type === "red") return `rgba(225, 29, 72, ${alpha})`;
      return `rgba(37, 99, 235, ${alpha})`;
    }

    function fillColorFor(type, alpha) {
      if (type === "green") return `rgba(16, 185, 129, ${alpha})`;
      if (type === "red") return `rgba(225, 29, 72, ${alpha})`;
      return `rgba(37, 99, 235, ${alpha})`;
    }

    function drawFrame() {
      ctx.clearRect(0, 0, width, height);

      const maxDist = 145;
      for (let i = 0; i < nodes.length; i += 1) {
        const a = nodes[i];
        if (!prefersReducedMotion) {
          a.x += a.vx;
          a.y += a.vy;
          if (a.x < 0 || a.x > width) a.vx *= -1;
          if (a.y < 0 || a.y > height) a.vy *= -1;
        }

        for (let j = i + 1; j < nodes.length; j += 1) {
          const b = nodes[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const dist = Math.hypot(dx, dy);
          if (dist < maxDist) {
            const alpha = ((1 - dist / maxDist) * 0.16).toFixed(3);
            ctx.strokeStyle = strokeColorFor(a.colorType, alpha);
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }

      for (let i = 0; i < nodes.length; i += 1) {
        const n = nodes[i];
        ctx.fillStyle = fillColorFor(n.colorType, "0.28");
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
        ctx.fill();

        if (i % 5 === 0) {
          ctx.strokeStyle = strokeColorFor(n.colorType, "0.18");
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.r + 4, 0, Math.PI * 2);
          ctx.stroke();
        }
      }

      if (!prefersReducedMotion) {
        animationId = window.requestAnimationFrame(drawFrame);
      }
    }

    resize();
    drawFrame();

    window.addEventListener("resize", () => {
      if (animationId) {
        window.cancelAnimationFrame(animationId);
      }
      resize();
      drawFrame();
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initTechPhraseMotion();
    initTechNetworkCanvas();
  });
})();
