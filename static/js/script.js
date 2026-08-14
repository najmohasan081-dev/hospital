// CarePlus Hospital - frontend interactions

document.addEventListener("DOMContentLoaded", function () {
  // Render Lucide icons
  if (typeof lucide !== "undefined") {
    lucide.createIcons();
  }

  // Mobile sidebar toggle
  const sidebar = document.getElementById("sidebar");
  const toggleBtn = document.getElementById("sidebar-toggle");
  const backdrop = document.getElementById("sidebar-backdrop");

  function openSidebar() {
    if (!sidebar || !backdrop) return;
    sidebar.classList.remove("-translate-x-full");
    backdrop.classList.remove("hidden");
  }

  function closeSidebar() {
    if (!sidebar || !backdrop) return;
    sidebar.classList.add("-translate-x-full");
    backdrop.classList.add("hidden");
  }

  if (toggleBtn) toggleBtn.addEventListener("click", openSidebar);
  if (backdrop) backdrop.addEventListener("click", closeSidebar);

  // Password show / hide toggle (login page)
  const passwordInput = document.getElementById("password");
  const togglePassword = document.getElementById("toggle-password");

  if (passwordInput && togglePassword) {
    const eyeIcon = togglePassword.querySelector('[data-lucide="eye"]');
    const eyeOffIcon = togglePassword.querySelector('[data-lucide="eye-off"]');

    togglePassword.addEventListener("click", function () {
      const isHidden = passwordInput.type === "password";
      passwordInput.type = isHidden ? "text" : "password";
      if (eyeIcon) eyeIcon.classList.toggle("hidden", isHidden);
      if (eyeOffIcon) eyeOffIcon.classList.toggle("hidden", !isHidden);
    });
  }

  // Auto-dismiss flash messages
  document.querySelectorAll("[data-flash]").forEach(function (el) {
    setTimeout(function () {
      el.style.transition = "opacity 0.4s ease, transform 0.4s ease";
      el.style.opacity = "0";
      el.style.transform = "translateY(-4px)";
      setTimeout(function () {
        el.remove();
      }, 400);
    }, 4500);
  });
});
