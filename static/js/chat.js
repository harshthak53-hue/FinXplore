// Ai Chat page (templates/ai_chat.html). The page only looks and feels finished for now:
// there is no AI behind it yet, so every reply is a "coming soon" message.
(() => {
  const $ = (id) => document.getElementById(id);
  const layout = $("layout"), messages = $("messages"), input = $("chat-input");
  const send = $("send"), history = $("history"), title = $("chat-title"), suggest = $("suggest");

  const REPLY = "The AI assistant is not connected yet, so I can't answer this. " +
    "Soon you will be able to ask about your income, expenses, assets, loans and wealth score here.";

  // Chats started on this page. They only live until the page is closed.
  const chats = [{ title: "New chat", log: [] }];
  let current = chats[0];

  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const bot = () => {
    const wrap = make("div", "fx-bot");
    const img = make("img");
    img.src = window.FX_BOT;
    img.alt = "";
    wrap.append(img);
    return wrap;
  };
  const scrollDown = () => { messages.scrollTop = messages.scrollHeight; };

  function addMessage(role, text) {
    const row = make("div", `fx-msg fx-msg-${role}`);
    if (role === "ai") row.append(bot());
    row.append(make("div", "fx-bubble", text));
    messages.append(row);
    scrollDown();
    return row;
  }

  function renderChat() {
    messages.replaceChildren();
    title.textContent = current.title;
    if (!current.log.length) {
      const welcome = make("div", "fx-welcome-chat");
      welcome.append(bot(), make("h2", "", "How can I help with your money today?"),
        make("p", "", "Ask about your spending, savings, loans or wealth score."));
      messages.append(welcome);
    }
    current.log.forEach((item) => addMessage(item.role, item.text));
    suggest.hidden = current.log.length > 0;
    renderHistory();
  }

  function renderHistory() {
    history.replaceChildren();
    history.append(make("h3", "", "This session"));
    chats.forEach((chat) => {
      const item = make("button", "", chat.title);
      item.type = "button";
      if (chat === current) item.setAttribute("aria-current", "true");
      item.addEventListener("click", () => { current = chat; layout.classList.remove("fx-side-open"); renderChat(); });
      history.append(item);
    });
  }

  function ask(text) {
    text = text.trim();
    if (!text) return;
    if (!current.log.length) current.title = text.length > 34 ? text.slice(0, 34) + "..." : text;
    current.log.push({ role: "me", text });
    suggest.hidden = true;
    messages.querySelector(".fx-welcome-chat")?.remove();
    title.textContent = current.title;
    addMessage("me", text);
    renderHistory();

    const waiting = make("div", "fx-msg fx-msg-ai");
    const dots = make("div", "fx-typing");
    dots.append(make("i"), make("i"), make("i"));
    waiting.append(bot(), dots);
    messages.append(waiting);
    scrollDown();
    const chat = current;
    setTimeout(() => {
      waiting.remove();
      chat.log.push({ role: "ai", text: REPLY });
      if (chat === current) addMessage("ai", REPLY);
    }, 900);
  }

  function resize() {
    input.style.height = "auto";
    input.style.height = `${input.scrollHeight}px`;
    send.disabled = !input.value.trim();
  }
  input.addEventListener("input", resize);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      $("chat-form").requestSubmit();
    }
  });
  $("chat-form").addEventListener("submit", (event) => {
    event.preventDefault();
    ask(input.value);
    input.value = "";
    resize();
  });
  suggest.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => ask(b.textContent)));
  $("new-chat").addEventListener("click", () => {
    if (current.log.length) { current = { title: "New chat", log: [] }; chats.unshift(current); }
    layout.classList.remove("fx-side-open");
    renderChat();
    input.focus();
  });
  $("side-toggle").addEventListener("click", () => layout.classList.toggle("fx-side-open"));

  renderChat();
})();