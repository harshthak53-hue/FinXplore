(() => {
  const { supabaseUrl, supabaseKey } = document.body.dataset;
  const db = window.supabase.createClient(supabaseUrl, supabaseKey);

  const form = document.getElementById("login-form");
  const googleBtn = document.getElementById("google-btn");
  const errorBox = document.getElementById("error");
  const buttons = document.querySelectorAll(".fx-btn");

  const showError = (message) => { errorBox.textContent = message; };
  const setBusy = (busy) => buttons.forEach((b) => { b.disabled = busy; });

  // Give the Supabase token to Flask, which verifies it and starts the session.
  async function finishLogin(session) {
    const res = await fetch("/auth/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ access_token: session.access_token }),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || "Login failed. Please try again.");

    await db.auth.signOut({ scope: "local" }); // Flask owns the session from here
    alert("You are now successfully logged in");
    window.location.href = "/homepage";
  }

  // Email + password
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError("");
    setBusy(true);
    try {
      const { data, error } = await db.auth.signInWithPassword({
        email: document.getElementById("email").value.trim(),
        password: document.getElementById("password").value,
      });
      if (error) throw error;
      await finishLogin(data.session);
    } catch (err) {
      showError(err.message);
      setBusy(false);
    }
  });

  // Google: send the user to Google, they come back to /login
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

  // Back from Google: finish the login with the session Supabase found in the URL
  (async () => {
    const hash = new URLSearchParams(window.location.hash.slice(1));
    const query = new URLSearchParams(window.location.search);
    const oauthError = hash.get("error_description") || query.get("error_description");
    const returned = hash.has("access_token") || query.has("code");
    if (!oauthError && !returned) return;

    if (oauthError) {
      showError(oauthError);
      return;
    }
    setBusy(true);
    try {
      const { data, error } = await db.auth.getSession();
      if (error || !data.session) throw error || new Error("Google login failed. Please try again.");
      await finishLogin(data.session);
    } catch (err) {
      showError(err.message);
      setBusy(false);
      history.replaceState(null, "", "/login");
    }
  })();
})();