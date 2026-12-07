// Small DOM + page helpers shared by every page script.
import { session } from "./api.js";

/** Create an element. Children are inserted as text, so user content can never inject HTML. */
export function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
        if (value === null || value === undefined || value === false) continue;
        if (key === "class") node.className = value;
        else if (key === "text") node.textContent = value;
        else if (key.startsWith("on") && typeof value === "function") {
            node.addEventListener(key.slice(2).toLowerCase(), value);
        } else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat()) {
        if (child === null || child === undefined || child === false) continue;
        node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
}

export function toast(message, type = "info") {
    let host = document.getElementById("toast-host");
    if (!host) {
        host = el("div", { id: "toast-host", "aria-live": "polite" });
        document.body.append(host);
    }
    const item = el("div", { class: `toast toast-${type}`, role: type === "error" ? "alert" : "status" }, message);
    host.append(item);
    setTimeout(() => item.remove(), 4500);
}

export function setFieldState(input, ok) {
    input.classList.toggle("valid", ok);
    input.classList.toggle("invalid", !ok);
    input.setAttribute("aria-invalid", String(!ok));
}

export function clearFieldStates(form) {
    form.querySelectorAll(".valid, .invalid").forEach((node) => {
        node.classList.remove("valid", "invalid");
        node.removeAttribute("aria-invalid");
    });
}

/** Show messages (string or array; "\n" splits into separate lines) in a container. */
export function showMessages(container, messages, kind = "error") {
    container.replaceChildren();
    const list = (Array.isArray(messages) ? messages : [messages])
        .flatMap((message) => String(message).split("\n"))
        .filter(Boolean);
    for (const message of list) container.append(el("p", { class: `${kind}-text` }, message));
}

export const clearMessages = (container) => container.replaceChildren();

export function formatMinutes(total) {
    if (total < 60) return `${total} min`;
    const hours = Math.floor(total / 60);
    const minutes = total % 60;
    return minutes ? `${hours} h ${minutes} min` : `${hours} h`;
}

export function formatDate(iso) {
    const date = new Date(iso);
    return Number.isNaN(date.getTime())
        ? ""
        : date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export function debounce(fn, wait = 250) {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => fn(...args), wait);
    };
}

export function redirectIfLoggedIn(target = "/recipes") {
    if (session.isLoggedIn) {
        window.location.replace(target);
        return true;
    }
    return false;
}

/** Pages that need an account call this first. Returns false (and redirects) if logged out. */
export function requireAuth() {
    if (!session.isLoggedIn) {
        window.location.replace("/login");
        return false;
    }
    return true;
}

/** Show/hide nav items by login state, wire up the logout button. */
export function initPage() {
    const loggedIn = session.isLoggedIn;
    document.querySelectorAll('[data-auth="in"]').forEach((node) => node.classList.toggle("hidden", !loggedIn));
    document.querySelectorAll('[data-auth="out"]').forEach((node) => node.classList.toggle("hidden", loggedIn));

    const logout = document.getElementById("logout-btn");
    if (logout) {
        logout.addEventListener("click", () => {
            session.clear();
            window.location.href = "/login";
        });
    }
    document.querySelectorAll(".top-nav a").forEach((link) => {
        if (link.getAttribute("href") === window.location.pathname) link.setAttribute("aria-current", "page");
    });
}
