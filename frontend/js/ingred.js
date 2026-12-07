// Add ingredients, browse the shared ingredient list, delete the ones you created.
import { api } from "./api.js";
import { debounce, el, initPage, requireAuth, setFieldState, showMessages, toast } from "./ui.js";

if (requireAuth()) init();

async function init() {
    initPage();

    const form = document.getElementById("ingredient-form");
    const nameInput = document.getElementById("ingredient-name");
    const categoryInput = document.getElementById("category");
    const messages = document.getElementById("error-messages");
    const listEl = document.getElementById("ingredient-list");
    const searchInput = document.getElementById("ingredient-search");
    const submitBtn = document.getElementById("submit-btn");

    let myId = null;
    try { myId = (await api.me()).id; } catch { /* api.js already redirects on 401 */ }

    async function loadList() {
        try {
            const items = await api.listIngredients({ q: searchInput.value.trim(), limit: 100 });
            if (!items.length) {
                listEl.replaceChildren(el("li", {}, "No ingredients found."));
                return;
            }
            listEl.replaceChildren(...items.map((item) =>
                el("li", {},
                    el("span", {},
                        el("span", { class: "name" }, item.name),
                        item.category ? el("span", { class: "cat" }, item.category) : null),
                    item.created_by === myId
                        ? el("button", {
                            type: "button",
                            class: "btn btn-danger btn-small",
                            "aria-label": `Delete ${item.name}`,
                            onclick: () => remove(item),
                        }, "Delete")
                        : null)));
        } catch (error) {
            listEl.replaceChildren(el("li", { class: "error-text" }, error.message));
        }
    }

    async function remove(item) {
        if (!window.confirm(`Delete ingredient "${item.name}"?`)) return;
        try {
            await api.deleteIngredient(item.id);
            toast("Ingredient deleted", "success");
            loadList();
        } catch (error) {
            toast(error.message, "error");
        }
    }

    form.addEventListener("input", (event) => event.target.classList.remove("invalid", "valid"));

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const errors = [];
        const nameOk = nameInput.value.trim() !== "";
        const categoryOk = categoryInput.value.trim() !== "";
        setFieldState(nameInput, nameOk);
        setFieldState(categoryInput, categoryOk);
        if (!nameOk) errors.push("Ingredient name is required.");
        if (!categoryOk) errors.push("Category is required.");
        if (errors.length) {
            showMessages(messages, errors);
            return;
        }

        submitBtn.disabled = true;
        try {
            await api.createIngredient({ name: nameInput.value.trim(), category: categoryInput.value.trim() });
            toast("Ingredient added", "success");
            form.reset();
            [nameInput, categoryInput].forEach((input) => input.classList.remove("valid", "invalid"));
            messages.replaceChildren();
            loadList();
        } catch (error) {
            showMessages(messages, error.message);
            setFieldState(nameInput, false);
        } finally {
            submitBtn.disabled = false;
        }
    });

    searchInput.addEventListener("input", debounce(loadList, 300));
    loadList();
}
