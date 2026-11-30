(async () => {
  const banner = document.getElementById("ai-sign-in-banner");
  const alertElement = document.getElementById("ai-sign-in-alert");
  if (!banner || !alertElement) return;

  alertElement.addEventListener("visibleChange", (event) => {
    if (event.detail?.visible === false) {
      banner.hidden = true;
    }
  });

  try {
    await initAuth();
    banner.hidden = isUserSignedIn();
    banner.querySelector("a").addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      signInWithArmId();
    });
  } catch (error) {
    console.warn("Unable to check Arm ID sign-in status:", error);
    banner.hidden = false;
  }
})();
