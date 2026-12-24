(() => {
  const { supabaseUrl, supabaseKey } = document.body.dataset;
  const db = window.supabase.createClient(supabaseUrl, supabaseKey);

  const form = document.getElementById("signup-form");
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const confirmInput = document.getElementById("confirm");
  const errorBox = document.getElementById("error");
  const googleBtn = document.getElementById("google-btn");
  const buttons = document.querySelectorAll("#signup-card .fx-btn");
  const MIN_LENGTH = 8;

  const showError = (message, field) => {
    errorBox.textContent = message;
    confirmInput.classList.toggle("fx-invalid", field === "confirm");
    passwordInput.classList.toggle("fx-invalid", field === "password");
  };
  const setBusy = (busy) => buttons.forEach((b) => { b.disabled = busy; });

  // The user is created and (if Supabase asks for email confirmation) must click the link first.
  function showCheckEmail(email) {
    document.getElementById("sent-to").textContent = email;
    document.getElementById("signup-card").hidden = true;
    document.getElementById("check-card").hidden = false;
  }

  // Confirmation switched off in Supabase: the user already has a session, so log in right away.
  async function finishLogin(session) {
    const res = await fetch("/auth/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ access_token: session.access_token }),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || "Could not log you in. Please try again.");
    await db.auth.signOut({ scope: "local" }); // Flask owns the session from here
    window.location.href = "/homepage";
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError("");
    const email = emailInput.value.trim();
    const password = passwordInput.value;
    if (!email || !emailInput.checkValidity()) return showError("Please enter a valid email address.");
    if (password.length < MIN_LENGTH) return showError(`Your password needs ${MIN_LENGTH} or more characters.`, "password");
    if (password !== confirmInput.value) return showError("Passwords do not match. Please type them again.", "confirm");

    setBusy(true);
    try {
      const { data, error } = await db.auth.signUp({
        email,
        password,
        options: { emailRedirectTo: `${window.location.origin}/login` },
      });
      if (error) throw error;
      // Supabase hides "already registered" by returning a user with no identities
      if (data.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) {
        throw new Error("This email already has an account. Please log in instead.");
      }
      if (data.session) {
        await finishLogin(data.session);
        return;
      }
      showCheckEmail(email);
    } catch (err) {
      showError(err.message || "Sign up failed. Please try again.");
    }
    setBusy(false);
  });

  // Google sign-up is the same flow as Google login: Supabase creates the account if it is new
  googleBtn.addEventListener("click", async () => {
    showError("");
    setBusy(true);
    const { error } = await db.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: `${window.location.origin}/login` },
    });
    if (error) {
      showError(error.message);
      setBusy(false);
    }
  });

  document.getElementById("resend-btn").addEventListener("click", async () => {
    const note = document.getElementById("resend-note");
    note.textContent = "";
    const { error } = await db.auth.resend({
      type: "signup",
      email: emailInput.value.trim(),
      options: { emailRedirectTo: `${window.location.origin}/login` },
    });
    note.textContent = error ? error.message : "Sent. Please check your inbox again.";
  });
})();