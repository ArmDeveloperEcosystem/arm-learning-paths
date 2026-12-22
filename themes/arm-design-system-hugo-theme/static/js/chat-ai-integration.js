function setUpGuestPanel(chatAi) {
  const fragment = document.getElementById("ava-guest-panel-template").content.cloneNode(true);
  const panel = fragment.querySelector("dialog");
  panel.querySelector(".ava-register").href = ARM_ID_REGISTRATION_URL;
  const loginButton = panel.querySelector(".ava-guest-account button");
  const status = panel.querySelector('[role="status"]');
  const prompt = status.textContent;
  loginButton.addEventListener("click", async () => {
    status.textContent = prompt;
    try {
      await signInWithArmId(loginButton);
    } catch {
      status.textContent = "We couldn’t open Arm ID sign-in. Please try again.";
    }
  });
  chatAi.shadowRoot.append(fragment);

  // Intercept the launcher's click before the widget starts its own login.
  // Let the dialog's native close, links, and buttons handle their own events.
  chatAi.addEventListener("click", (event) => {
    if (event.composedPath().includes(panel)) return;
    event.preventDefault();
    event.stopPropagation();
    panel.showModal();
  }, { capture: true });
}

(async () => {
  try {
    await initAuth();

    const account = getAccount();
    const claims = await getIdTokenClaimsForAccount(account);
    const email = getEmailClaimValue(claims);
    const chatbotApiUrl = atob(window.chatbotApiUrlEncoded || "");

    if (!chatbotApiUrl) {
      throw new Error("HUGO_CHATBOT_API is not configured");
    }
    if (account && !email) return;

    await customElements.whenDefined("chat-ai");
    const chatAi = document.createElement("chat-ai");
    chatAi.id = "chat-ai";
    chatAi.setAttribute("theme", "dark");
    chatAi.setAttribute("title", "Arm Virtual Assistant");
    chatAi.setAttribute("app-name", "learning-paths");
    chatAi.setAttribute("api-url", chatbotApiUrl);
    if (email) {
      chatAi.setAttribute("current-page", "true");
      chatAi.setAttribute("content", document.getElementById("ava-overview").innerHTML.trim());
      chatAi.setAttribute("tnc-url", "/terms-and-conditions/arm-virtual-assistant/");
      chatAi.setAttribute("stream", "false");
      chatAi.setAttribute("login-hint", email);
      chatAi.setAttribute("redirect-url", window.location.origin + "/");
      chatAi.setAttribute("login-on-load", "true");
    } else {
      chatAi.setAttribute("login-on-load", "false");
      chatAi.setAttribute("current-page", "false");
      setUpGuestPanel(chatAi);
    }

    document.body.appendChild(chatAi);
    window.chatAiRef = chatAi;
  } catch (error) {
    console.warn("Unable to initialize Arm Virtual Assistant:", error);
  }
})();
