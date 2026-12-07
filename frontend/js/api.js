// Thin wrapper around fetch(): attaches the JWT, parses errors, handles expired sessions.

const TOKEN_KEY = "cookbook_token";

export const session = {
    get token() {
        try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
    },
    set(token) {
        try { localStorage.setItem(TOKEN_KEY, token); } catch { /* storage disabled */ }
    },
    clear() {
        try { localStorage.removeItem(TOKEN_KEY); } catch { /* storage disabled */ }
    },
    get isLoggedIn() {
        return Boolean(this.token);
    },
};

export class ApiError extends Error {
    constructor(message, status) {
        super(message);
        this.name = "ApiError";
        this.status = status;
    }
}

// FastAPI returns `detail` as a string, or as a list for validation errors (422).
function messageFromDetail(detail, fallback) {
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
        const lines = detail.map((item) => {
            const field = Array.isArray(item.loc)
                ? item.loc.filter((part) => typeof part === "string" && part !== "body").join(" › ")
                : "";
            const msg = String(item.msg || "Invalid value").replace(/^Value error, /, "");
            return field ? `${field}: ${msg}` : msg;
        });
        if (lines.length) return lines.join("\n");
    }
    return fallback;
}

export function buildQuery(params = {}) {
    const search = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
        if (value === undefined || value === null || value === "") continue;
        if (Array.isArray(value)) value.forEach((item) => search.append(key, item));
        else search.append(key, String(value));
    }
    const text = search.toString();
    return text ? `?${text}` : "";
}

export async function request(path, { method = "GET", json, form, auth = true } = {}) {
    const headers = { Accept: "application/json" };
    const options = { method, headers };
    if (auth && session.token) headers.Authorization = `Bearer ${session.token}`;
    if (json !== undefined) {
        headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(json);
    } else if (form) {
        options.body = form; // the browser sets the multipart boundary itself
    }

    let response;
    try {
        response = await fetch(path, options);
    } catch {
        throw new ApiError("Cannot reach the server. Check your connection and try again.", 0);
    }
    if (response.status === 204) return null;

    let data = null;
    try { data = await response.json(); } catch { /* empty or non-JSON body */ }

    if (!response.ok) {
        // An expired/invalid token on an authenticated call: go back to the login page.
        if (response.status === 401 && auth && session.token) {
            session.clear();
            window.location.href = "/login?expired=1";
        }
        throw new ApiError(
            messageFromDetail(data && data.detail, `Request failed (${response.status})`),
            response.status
        );
    }
    return data;
}

export const api = {
    signup: (payload) => request("/api/signup", { method: "POST", json: payload, auth: false }),
    async login(email, password) {
        const token = await request("/api/login", { method: "POST", json: { email, password }, auth: false });
        session.set(token.access_token);
        return token;
    },
    me: () => request("/api/me"),

    listRecipes: (params) => request(`/api/recipes${buildQuery(params)}`),
    getRecipe: (id) => request(`/api/recipes/${id}`),
    createRecipe: (payload) => request("/api/recipes", { method: "POST", json: payload }),
    updateRecipe: (id, payload) => request(`/api/recipes/${id}`, { method: "PUT", json: payload }),
    deleteRecipe: (id) => request(`/api/recipes/${id}`, { method: "DELETE" }),
    uploadImage(file) {
        const form = new FormData();
        form.append("file", file);
        return request("/api/uploads/image", { method: "POST", form });
    },

    listIngredients: (params) => request(`/api/ingredients${buildQuery(params)}`),
    createIngredient: (payload) => request("/api/ingredients", { method: "POST", json: payload }),
    deleteIngredient: (id) => request(`/api/ingredients/${id}`, { method: "DELETE" }),
};
