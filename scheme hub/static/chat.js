(() => {
  const cfg = window.SCHEMEHUB_CHAT || {};
  const form = document.getElementById("chatForm");
  const input = document.getElementById("chatInput");
  const log = document.getElementById("chatLog");
  const submitBtn = document.getElementById("chatSubmit");

  const getCookie = (name) => {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(";").shift();
    return "";
  };

  const append = (role, content, options = {}) => {
    const row = document.createElement("div");
    row.className = role === "user" ? "flex justify-end" : "flex justify-start";

    const bubble = document.createElement("div");
    bubble.className = role === "user" ? "chat-bubble chat-user whitespace-pre-line" : "chat-bubble chat-bot whitespace-pre-line";
    if (options.isTyping) {
      bubble.innerHTML = '<span class="typing-dots"><span></span><span></span><span></span></span>';
    } else {
      bubble.textContent = content;
    }
    row.appendChild(bubble);

    log.appendChild(row);
    log.scrollTop = log.scrollHeight;
  };

  const send = async (message) => {
    append("user", message);
    append("assistant", "", { isTyping: true });
    const typingEl = log.lastElementChild;
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.classList.add("btn-loading");
      submitBtn.textContent = "Sending...";
    }
    if (input) input.disabled = true;

    try {
      const csrfToken = getCookie("csrftoken");
      const res = await fetch(cfg.endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ message }),
      });
      const data = await res.json();
      typingEl.remove();
      if (!res.ok) {
        append("assistant", data.error || "Something went wrong.");
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.classList.remove("btn-loading");
          submitBtn.textContent = "Send";
        }
        if (input) input.disabled = false;
        return;
      }
      append("assistant", data.reply || "");
    } catch (e) {
      typingEl.remove();
      append("assistant", "Network error. Please try again.");
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.classList.remove("btn-loading");
        submitBtn.textContent = "Send";
      }
      if (input) {
        input.disabled = false;
        input.focus();
      }
    }
  };

  if (form && input && log) {
    // scroll to bottom on load
    log.scrollTop = log.scrollHeight;

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const msg = (input.value || "").trim();
      if (!msg) return;
      input.value = "";
      send(msg);
    });
  }
})();

