// Login and signup pages (the form's data-mode attribute selects the behaviour).
import { api } from "./api.js";
import { clearFieldStates, initPage, redirectIfLoggedIn, setFieldState, showMessages } from "./ui.js";

const form = document.getElementById("auth-form");
const mode = form.dataset.mode; // "login" | "signup"
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const usernameInput = document.getElementById("username"); // signup only
const messages = document.getElementById("form-messages");
const submitButton = form.querySelector('button[type="submit"]');

initPage();
if (!redirectIfLoggedIn()) {
    const params = new URLSearchParams(window.location.search);
    if (params.get("expired")) showMessages(messages, "Your session has expired. Please log in again.", "info");
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const USERNAME_RE = /^[A-Za-z0-9_.-]{3,50}$/;

const checks = [
    {
        input: emailInput,
        ok: (v) => EMAIL_RE.test(v.trim()),
        message: "Please enter a valid email address.",
    },
    {
        input: passwordInput,
        ok: (v) => mode === "login" ? v.length > 0 : v.length >= 8 && new TextEncoder().encode(v).length <= 72,
        message: mode === "login" ? "Please enter your password." : "Password must be 8-72 characters.",
    },
];
if (usernameInput) {
    checks.unshift({
        input: usernameInput,
        ok: (v) => USERNAME_RE.test(v.trim()),
        message: "Username must be 3-50 characters: letters, numbers, dots, dashes or underscores.",
    });
}

// Live validation (only once the user has typed something).
for (const { input, ok } of checks) {
    input.addEventListener("input", () => setFieldState(input, ok(input.value)));
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearFieldStates(form);
    const errors = [];
    for (const { input, ok, message } of checks) {
        const valid = ok(input.value);
        setFieldState(input, valid);
        if (!valid) errors.push(message);
    }
    if (errors.length) {
        showMessages(messages, errors);
        return;
    }

    submitButton.disabled = true;
    showMessages(messages, mode === "signup" ? "Creating your account…" : "Logging in…", "info");
    try {
        const email = emailInput.value.trim();
        if (mode === "signup") {
            await api.signup({ email, username: usernameInput.value.trim(), password: passwordInput.value });
        }
        await api.login(email, passwordInput.value);
        window.location.href = "/recipes";
    } catch (error) {
        showMessages(messages, error.message);
        if (error.status === 401 || error.status === 409) setFieldState(emailInput, false);
    } finally {
        submitButton.disabled = false;
    }
});
