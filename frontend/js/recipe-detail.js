// Single recipe page (/recipes/<id>) with edit/delete for the owner.
import { api, session } from "./api.js";
import { el, formatDate, formatMinutes, initPage, toast } from "./ui.js";

initPage();

const container = document.getElementById("recipe-detail");
const recipeId = Number(window.location.pathname.split("/").filter(Boolean).pop());

function showProblem(message) {
    container.replaceChildren(el("div", { class: "detail-body" },
        el("h1", {}, "Recipe unavailable"),
        el("p", {}, message),
        el("a", { class: "btn", href: "/recipes" }, "Back to recipes")));
}

const heroPlaceholder = () =>
    el("div", { class: "card-placeholder hero hero-placeholder", "aria-hidden": "true" }, "🍲");

function heroImage(recipe) {
    const img = el("img", { class: "hero", src: recipe.image_url, alt: recipe.title });
    img.addEventListener("error", () => img.replaceWith(heroPlaceholder()), { once: true });
    return img;
}

function render(recipe, isOwner) {
    document.title = `${recipe.title} | CookBook`;

    const facts = [`⏱ ${formatMinutes(recipe.cooking_time)}`, `🍽 ${recipe.servings} serving${recipe.servings === 1 ? "" : "s"}`];
    if (recipe.calories !== null) facts.push(`🔥 ${recipe.calories} kcal / serving`);

    const actions = [el("a", { class: "btn btn-outline", href: "/recipes" }, "← All recipes")];
    if (isOwner) {
        actions.push(
            el("a", { class: "btn btn-secondary", href: `/add-recipe?edit=${recipe.id}` }, "Edit"),
            el("button", { type: "button", class: "btn btn-danger", id: "delete-btn", onclick: () => remove(recipe) }, "Delete")
        );
    }

    container.replaceChildren(
        recipe.image_url ? heroImage(recipe) : heroPlaceholder(),
        el("div", { class: "detail-body" },
            el("h1", {}, recipe.title),
            el("p", {}, `By ${recipe.owner_username || "unknown"} · ${formatDate(recipe.created_at)}`),
            recipe.description ? el("p", {}, recipe.description) : null,
            el("div", { class: "detail-meta" }, facts.map((f) => el("span", {}, f))),
            recipe.devices.length || recipe.allergens.length
                ? el("div", { class: "chips" },
                    recipe.devices.map((d) => el("span", { class: "chip" }, d)),
                    recipe.allergens.map((a) => el("span", { class: "chip chip-allergen" }, `contains ${a}`)))
                : null,
            el("h2", {}, "Ingredients"),
            recipe.ingredients.length
                ? el("ul", { class: "ingredient-list" },
                    recipe.ingredients.map((i) => {
                        // "2, chopped" -> amount "2" before the name, prep note after it
                        const [amount, ...note] = (i.quantity || "").split(",");
                        return el("li", {},
                            amount.trim() ? el("span", { class: "qty" }, `${amount.trim()} `) : null,
                            i.name,
                            note.length ? el("span", { class: "note" }, `, ${note.join(",").trim()}`) : null);
                    }))
                : el("p", {}, "No ingredients listed."),
            el("h2", {}, "Instructions"),
            el("p", { class: "instructions" }, recipe.instructions),
            el("div", { class: "detail-actions" }, actions))
    );
}

async function remove(recipe) {
    if (!window.confirm(`Delete "${recipe.title}"? This cannot be undone.`)) return;
    const button = document.getElementById("delete-btn");
    button.disabled = true;
    try {
        await api.deleteRecipe(recipe.id);
        toast("Recipe deleted", "success");
        setTimeout(() => { window.location.href = "/recipes"; }, 600);
    } catch (error) {
        button.disabled = false;
        toast(error.message, "error");
    }
}

async function main() {
    if (!Number.isInteger(recipeId) || recipeId < 1) return showProblem("That recipe link is not valid.");
    try {
        const recipe = await api.getRecipe(recipeId);
        let isOwner = false;
        if (session.isLoggedIn) {
            try { isOwner = (await api.me()).id === recipe.owner_id; } catch { /* treat as guest */ }
        }
        render(recipe, isOwner);
    } catch (error) {
        showProblem(error.status === 404 ? "This recipe doesn't exist (or was deleted)." : error.message);
    }
}

main();
