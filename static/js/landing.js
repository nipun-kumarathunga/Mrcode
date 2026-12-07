/* Mr.CODE Portal — Landing Hero Tech-Decode Effect & Low-Opacity Tech Network */

(function () {
  "use strict";

  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  function initTechDecodeEffect() {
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

    // Geometric/code glyphs only (no binary 0/1)
    const glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ/<>_+*#";
    let phraseIndex = 0;

    function scrambleTo(nextPhrase) {
      const length = nextPhrase.length;
      let frame = 0;
      const totalFrames = Math.max(18, Math.min(28, length + 8));

      target.classList.add("is-decoding");

      function step() {
        frame += 1;
        const progress = frame / totalFrames;
        const lockedCount = Math.floor(progress * length);

        let output = "";
        for (let i = 0; i < length; i += 1) {
          const ch = nextPhrase[i];
          if (ch === " ") {
            output += " ";
          } else if (i < lockedCount) {
            output += ch;
          } else {
            output += glyphs[Math.floor(Math.random() * glyphs.length)];
          }
        }
        target.textContent = output;

        if (frame < totalFrames) {
          window.requestAnimationFrame(step);
        } else {
          target.textContent = nextPhrase;
          target.classList.remove("is-decoding");
          window.setTimeout(() => {
            phraseIndex = (phraseIndex + 1) % phrases.length;
            scrambleTo(phrases[phraseIndex]);
          }, 2300);
        }
      }

      window.requestAnimationFrame(step);
    }

    window.setTimeout(() => {
      phraseIndex = (phraseIndex + 1) % phrases.length;
      scrambleTo(phrases[phraseIndex]);
    }, 1800);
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

  function initAuthModals() {
    function openModal(modalId) {
      const modal = document.getElementById(modalId);
      if (!modal) {
        return;
      }
      modal.hidden = false;
      window.requestAnimationFrame(() => {
        modal.classList.add("is-open");
      });
      document.body.style.overflow = "hidden";
      const firstInput = modal.querySelector("input:not([type='hidden'])");
      if (firstInput) {
        window.setTimeout(() => firstInput.focus(), 140);
      }
    }

    function closeModal(modal) {
      if (!modal) {
        return;
      }
      modal.classList.remove("is-open");
      document.body.style.overflow = "";
      window.setTimeout(() => {
        if (!modal.classList.contains("is-open")) {
          modal.hidden = true;
        }
      }, 220);
    }

    document.querySelectorAll("[data-auth-modal-open]").forEach((trigger) => {
      trigger.addEventListener("click", (event) => {
        const modalId = trigger.dataset.authModalOpen;
        if (document.getElementById(modalId)) {
          event.preventDefault();
          openModal(modalId);
        }
      });
    });

    document.querySelectorAll("[data-auth-modal-close]").forEach((btn) => {
      btn.addEventListener("click", () => {
        closeModal(document.getElementById(btn.dataset.authModalClose));
      });
    });

    document.querySelectorAll("[data-auth-modal-switch]").forEach((link) => {
      link.addEventListener("click", (event) => {
        const targetId = link.dataset.authModalSwitch;
        const currentModal = link.closest(".auth-modal-overlay");
        if (document.getElementById(targetId)) {
          event.preventDefault();
          if (currentModal) {
            currentModal.classList.remove("is-open");
            currentModal.hidden = true;
          }
          openModal(targetId);
        }
      });
    });

    document.querySelectorAll(".auth-modal-overlay[id]").forEach((overlay) => {
      overlay.addEventListener("click", (event) => {
        if (event.target === overlay) {
          closeModal(overlay);
        }
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        const active = document.querySelector(".auth-modal-overlay[id].is-open");
        if (active) {
          closeModal(active);
        }
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initTechDecodeEffect();
    initTechNetworkCanvas();
    initAuthModals();
  });
})();
