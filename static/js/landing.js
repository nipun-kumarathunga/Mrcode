/* Mr.CODE Portal — Landing Hero Typing & Low-Opacity Tech Network */

(function () {
  "use strict";

  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  function initTypingEffect() {
    const target = document.getElementById("heroTypingWord");
    if (!target) {
      return;
    }

    const rawPhrases = target.dataset.phrases || "";
    const words = rawPhrases
      .split("|")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!words.length) {
      return;
    }

    if (prefersReducedMotion) {
      target.textContent = words[0];
      return;
    }

    let wordIndex = 0;
    let charIndex = words[0].length;
    let isDeleting = false;

    function tick() {
      const currentWord = words[wordIndex];
      if (isDeleting) {
        charIndex -= 1;
        target.textContent = currentWord.slice(0, charIndex);
        if (charIndex <= 0) {
          isDeleting = false;
          wordIndex = (wordIndex + 1) % words.length;
          window.setTimeout(tick, 260);
          return;
        }
        window.setTimeout(tick, 42);
      } else {
        charIndex += 1;
        target.textContent = currentWord.slice(0, charIndex);
        if (charIndex >= currentWord.length) {
          isDeleting = true;
          window.setTimeout(tick, 1550);
          return;
        }
        window.setTimeout(tick, 75);
      }
    }

    window.setTimeout(() => {
      isDeleting = true;
      tick();
    }, 1400);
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
      nodes = Array.from({ length: count }, (_, idx) => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.35,
        vy: (Math.random() - 0.5) * 0.35,
        r: Math.random() * 2 + 1.5,
        isGreen: idx % 3 === 0,
      }));
    }

    function drawFrame() {
      ctx.clearRect(0, 0, width, height);

      // Subtle circuit/constellation links (blue & green, low opacity, zero binary)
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
            const alpha = (1 - dist / maxDist) * 0.16;
            ctx.strokeStyle =
              a.isGreen || b.isGreen
                ? `rgba(16, 185, 129, ${alpha.toFixed(3)})`
                : `rgba(36, 118, 184, ${alpha.toFixed(3)})`;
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
        ctx.fillStyle = n.isGreen
          ? "rgba(16, 185, 129, 0.28)"
          : "rgba(36, 118, 184, 0.25)";
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
        ctx.fill();

        if (i % 5 === 0) {
          ctx.strokeStyle = n.isGreen
            ? "rgba(16, 185, 129, 0.18)"
            : "rgba(36, 118, 184, 0.18)";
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
    initTypingEffect();
    initTechNetworkCanvas();
  });
})();
