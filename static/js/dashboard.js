/* Mr.CODE Portal — Dashboard Filter & Navigation Helpers */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", () => {
    const filterForm = document.getElementById("dashboardFilterForm");
    if (!filterForm) {
      return;
    }

    const autoSubmitInputs = filterForm.querySelectorAll(
      "select[name='category'], input[name='only_with_explanation']"
    );
    autoSubmitInputs.forEach((input) => {
      input.addEventListener("change", () => {
        filterForm.submit();
      });
    });
  });
})();
