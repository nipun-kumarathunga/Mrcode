/* Mr.CODE Portal — Core UI & Fire Reaction Interactions */

(function () {
  "use strict";

  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) {
      return parts.pop().split(";").shift();
    }
    return "";
  }

  function showToast(message, variant) {
    const container = document.getElementById("mrcodeToastContainer");
    if (!container || typeof bootstrap === "undefined") {
      return;
    }

    const bgClass = variant === "error" ? "text-bg-danger" : "text-bg-dark";
    const toastEl = document.createElement("div");
    toastEl.className = `toast align-items-center ${bgClass} border-0`;
    toastEl.setAttribute("role", "status");
    toastEl.innerHTML =
      '<div class="d-flex">' +
      `<div class="toast-body">${message}</div>` +
      '<button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>' +
      "</div>";

    container.appendChild(toastEl);
    const toast = new bootstrap.Toast(toastEl, { delay: 2600 });
    toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
    toast.show();
  }

  async function handleReactionSubmit(event) {
    const form = event.target.closest(".js-reaction-form");
    if (!form) {
      return;
    }

    const updateId = form.dataset.updateId;
    if (!updateId || !window.fetch) {
      return;
    }

    event.preventDefault();
    const button = form.querySelector("button[type='submit']");
    const countSpan = form.querySelector(".js-fire-count");
    if (!button || button.disabled) {
      return;
    }

    const currentlyReacted = form.dataset.reacted === "true";
    const method = currentlyReacted ? "DELETE" : "POST";
    const csrfToken =
      form.querySelector("input[name='csrfmiddlewaretoken']")?.value ||
      getCookie("csrftoken");

    button.disabled = true;
    try {
      const response = await fetch(`/api/updates/${updateId}/react/`, {
        method,
        headers: {
          "X-CSRFToken": csrfToken,
          Accept: "application/json",
        },
        credentials: "same-origin",
      });

      if (!response.ok) {
        if (response.status === 401 || response.status === 403) {
          window.location.href = "/auth/login/";
          return;
        }
        throw new Error("Reaction request failed.");
      }

      const data = await response.json();
      const reacted = Boolean(data.user_has_reacted);
      form.dataset.reacted = reacted ? "true" : "false";
      button.classList.toggle("is-reacted", reacted);
      button.setAttribute("aria-pressed", reacted ? "true" : "false");
      if (countSpan && typeof data.fire_count === "number") {
        countSpan.textContent = String(data.fire_count);
      }
      showToast(
        reacted ? "Added Fire reaction." : "Removed Fire reaction.",
        "info"
      );
    } catch (err) {
      showToast("Could not update reaction. Please try again.", "error");
    } finally {
      button.disabled = false;
    }
  }

  function initFormSubmitLoading() {
    document.querySelectorAll("form[data-loading='true']").forEach((form) => {
      form.addEventListener("submit", () => {
        const submitBtn = form.querySelector("button[type='submit']");
        if (submitBtn && !submitBtn.disabled) {
          submitBtn.disabled = true;
          const loadingText = submitBtn.dataset.loadingText || "Processing...";
          submitBtn.dataset.originalText = submitBtn.innerHTML;
          submitBtn.innerHTML =
            '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>' +
            loadingText;
        }
      });
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.addEventListener("submit", handleReactionSubmit);
    initFormSubmitLoading();
  });

  window.MrCodeUI = { showToast };
})();
