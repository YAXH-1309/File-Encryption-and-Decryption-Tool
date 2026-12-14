document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-file-input]").forEach((input) => {
    input.addEventListener("change", () => {
      const label = input.closest(".drop-zone")?.querySelector("[data-file-name]");
      if (label) label.textContent = input.files?.[0]?.name || "No file selected";
    });
  });

  document.querySelectorAll("[data-toggle-password]").forEach((button) => {
    button.addEventListener("click", () => {
      const field = document.getElementById(button.dataset.togglePassword);
      if (!field) return;
      const reveal = field.type === "password";
      field.type = reveal ? "text" : "password";
      button.textContent = reveal ? "Hide" : "Show";
      button.setAttribute("aria-label", reveal ? "Hide password" : "Show password");
    });
  });

  document.querySelectorAll("[data-file-form]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!form.reportValidity()) event.preventDefault();
    });
  });
});
