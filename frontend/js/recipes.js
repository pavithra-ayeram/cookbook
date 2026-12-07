// Recipe browser: server-side search + filters, tabs, "load more" pagination.
import { api, session } from "./api.js";
import { debounce, el, formatMinutes, initPage } from "./ui.js";

initPage();

const PAGE_SIZE = 12;

const state = {
    tab: "all",            // "all" | "mine"
    tags: [],              // [{ type: "ingredient" | "allergen" | "device", value }]
    q: "",
    maxTime: "",
    maxCalories: "",
    skip: 0,
    total: 0,
    loading: false,
};

const resultsEl = document.getElementById("recipe-results");
const summaryEl = document.getElementById("results-summary");
const loadMoreBtn = document.getElementById("load-more");
const tagsEl = document.getElementById("selected-filters");
const searchInput = document.getElementById("search-input");
const timeInput = document.getElementById("time-filter");
const caloriesInput = document.getElementById("calories-filter");
const sidebar = document.getElementById("sidebar");
const mainContent = document.getElementById("main-content");
const toggleBtn = document.getElementById("sidebar-toggle");
const tabButtons = document.querySelectorAll(".tabs button");

/* ------------------------------ filter tags ------------------------------ */

const TAG_LABELS = { ingredient: "+", allergen: "no", device: "🍳" };

function renderTags() {
    tagsEl.replaceChildren(
        ...state.tags.map((tag) =>
            el("span", { class: `filter-tag tag-${tag.type}` },
                `${TAG_LABELS[tag.type]} ${tag.value}`,
                el("button", {
                    type: "button",
                    "aria-label": `Remove ${tag.type} ${tag.value}`,
                    onclick: () => {
                        state.tags = state.tags.filter((t) => t !== tag);
                        renderTags();
                    },
                }, "×"))
        )
    );
}

function addTag(type, input) {
    const value = input.value.trim().toLowerCase();
    if (!value) return;
    if (!state.tags.some((t) => t.type === type && t.value === value)) {
        state.tags.push({ type, value });
        renderTags();
    }
    input.value = "";
    input.focus();
}

for (const [type, inputId, buttonId] of [
    ["ingredient", "ingredient-input", "add-ingredient"],
    ["allergen", "allergen-input", "avoid-allergen"],
    ["device", "device-input", "add-device"],
]) {
    const input = document.getElementById(inputId);
    document.getElementById(buttonId).addEventListener("click", () => addTag(type, input));
    input.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            addTag(type, input);
        }
    });
}

/* ------------------------------- rendering ------------------------------- */

const placeholder = () => el("div", { class: "card-placeholder", "aria-hidden": "true" }, "🍲");

// If the file is gone (e.g. the host wiped its disk), show the placeholder instead of a broken icon.
function cardImage(recipe) {
    const img = el("img", { src: recipe.image_url, alt: recipe.title, loading: "lazy" });
    img.addEventListener("error", () => img.replaceWith(placeholder()), { once: true });
    return img;
}

function recipeCard(recipe) {
    const meta = [`⏱ ${formatMinutes(recipe.cooking_time)}`];
    if (recipe.calories !== null && recipe.calories !== undefined) meta.push(`🔥 ${recipe.calories} kcal`);
    const chips = [
        ...recipe.devices.map((d) => el("span", { class: "chip" }, d)),
        ...recipe.allergens.map((a) => el("span", { class: "chip chip-allergen" }, `contains ${a}`)),
    ];
    return el("article", { class: "recipe-card" },
        el("a", { class: "card-link", href: `/recipes/${recipe.id}` },
            recipe.image_url ? cardImage(recipe) : placeholder(),
            el("div", { class: "card-body" },
                el("h3", {}, recipe.title),
                el("p", { class: "card-meta" }, meta.join(" · ")),
                recipe.description ? el("p", { class: "card-desc" }, recipe.description) : null,
                chips.length ? el("div", { class: "chips" }, chips) : null)));
}

function showMessage(text, className = "empty-state") {
    resultsEl.replaceChildren(el("p", { class: className }, text));
    summaryEl.textContent = "";
    loadMoreBtn.classList.add("hidden");
}

function updateSummary(shown) {
    summaryEl.textContent = state.total
        ? `Showing ${shown} of ${state.total} recipe${state.total === 1 ? "" : "s"}`
        : "";
    loadMoreBtn.classList.toggle("hidden", shown >= state.total);
}

/* -------------------------------- loading -------------------------------- */

function buildParams() {
    const valuesOf = (type) => state.tags.filter((t) => t.type === type).map((t) => t.value);
    return {
        q: state.q,
        ingredients: valuesOf("ingredient"),
        exclude_allergens: valuesOf("allergen"),
        devices: valuesOf("device"),
        max_time: state.maxTime,
        max_calories: state.maxCalories,
        mine: state.tab === "mine" ? "true" : "",
        skip: state.skip,
        limit: PAGE_SIZE,
    };
}

async function load({ append = false } = {}) {
    if (state.loading) return;
    state.loading = true;
    if (!append) {
        state.skip = 0;
        showMessage("Loading recipes…", "loading-state");
    }
    loadMoreBtn.disabled = true;
    try {
        const data = await api.listRecipes(buildParams());
        state.total = data.total;
        if (!append) resultsEl.replaceChildren();
        resultsEl.append(...data.items.map(recipeCard));
        state.skip += data.items.length;

        if (!resultsEl.children.length) {
            showMessage(
                state.tab === "mine" && !state.tags.length && !state.q
                    ? "You haven't added any recipes yet."
                    : "No recipes match your filters."
            );
        } else {
            updateSummary(state.skip);
        }
    } catch (error) {
        if (!append) showMessage(error.message, "empty-state");
        else summaryEl.textContent = error.message;
    } finally {
        state.loading = false;
        loadMoreBtn.disabled = false;
    }
}

/* -------------------------------- controls ------------------------------- */

function applyFilters() {
    state.q = searchInput.value.trim();
    state.maxTime = timeInput.value.trim();
    state.maxCalories = caloriesInput.value.trim();
    load();
}

document.getElementById("clear-filters").addEventListener("click", () => {
    state.tags = [];
    renderTags();
    document.getElementById("filter-form").reset();
    applyFilters();
});
document.getElementById("filter-form").addEventListener("submit", (event) => {
    event.preventDefault();
    applyFilters();
});
searchInput.addEventListener("input", debounce(applyFilters, 400));
loadMoreBtn.addEventListener("click", () => load({ append: true }));

toggleBtn.addEventListener("click", () => {
    const collapsed = sidebar.classList.toggle("collapsed");
    mainContent.classList.toggle("full-width", collapsed);
    toggleBtn.setAttribute("aria-expanded", String(!collapsed));
});

// "My recipes" only makes sense when logged in.
if (!session.isLoggedIn) {
    document.querySelector(".tabs").classList.add("hidden");
}
tabButtons.forEach((button) =>
    button.addEventListener("click", () => {
        state.tab = button.dataset.tab;
        tabButtons.forEach((b) => b.setAttribute("aria-selected", String(b === button)));
        load();
    })
);

load();
