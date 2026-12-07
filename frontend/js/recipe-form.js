// Create / edit a recipe (edit mode: /add-recipe?edit=<id>).
import { api } from "./api.js";
import { clearFieldStates, initPage, requireAuth, setFieldState, showMessages, toast } from "./ui.js";

const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

if (requireAuth()) init();

function parseIngredients(text) {
    // One ingredient per line, optional amount after a colon ("flour: 2 cups").
    // A line without a colon may also hold several comma-separated names.
    const items = [];
    for (const line of text.split(/\r?\n/)) {
        if (!line.trim()) continue;
        if (line.includes(":")) {
            const [name, ...rest] = line.split(":");
            if (name.trim()) items.push({ name: name.trim(), quantity: rest.join(":").trim() || null });
        } else {
            line.split(",").map((s) => s.trim()).filter(Boolean).forEach((name) => items.push({ name, quantity: null }));
        }
    }
    return items;
}

const toList = (text) => text.split(",").map((s) => s.trim()).filter(Boolean);

function init() {
    initPage();

    const form = document.getElementById("recipe-form");
    const fields = {
        title: document.getElementById("recipe-name"),
        description: document.getElementById("recipe-description"),
        time: document.getElementById("cooking-time"),
        servings: document.getElementById("servings"),
        calories: document.getElementById("calories"),
        devices: document.getElementById("cooking-devices"),
        allergens: document.getElementById("allergens"),
        ingredients: document.getElementById("recipe-ingredients"),
        steps: document.getElementById("recipe-steps"),
    };
    const imageInput = document.getElementById("recipe-image");
    const preview = document.getElementById("preview");
    const removeImageBtn = document.getElementById("remove-image");
    const messages = document.getElementById("error-messages");
    const submitBtn = document.getElementById("submit-btn");
    const heading = document.getElementById("form-heading");

    const editId = Number(new URLSearchParams(window.location.search).get("edit")) || null;
    let existingImageUrl = null;

    function showPreview(src) {
        if (src) {
            preview.src = src;
            preview.classList.add("visible");
            removeImageBtn.classList.remove("hidden");
        } else {
            preview.removeAttribute("src");
            preview.classList.remove("visible");
            removeImageBtn.classList.add("hidden");
        }
    }

    // A stored photo that no longer exists on the server: just show "no photo".
    preview.addEventListener("error", () => {
        if (!imageInput.files[0]) { existingImageUrl = null; showPreview(null); }
    });

    imageInput.addEventListener("change", () => {
        const file = imageInput.files[0];
        if (!file) return;
        if (!file.type.startsWith("image/") || file.size > MAX_IMAGE_BYTES) {
            imageInput.value = "";
            showMessages(messages, "Please choose an image smaller than 5 MB.");
            return;
        }
        messages.replaceChildren();
        const reader = new FileReader();
        reader.onload = (e) => showPreview(e.target.result);
        reader.readAsDataURL(file);
    });

    removeImageBtn.addEventListener("click", () => {
        imageInput.value = "";
        existingImageUrl = null;
        showPreview(null);
    });

    if (editId) {
        heading.textContent = "Edit Recipe";
        submitBtn.textContent = "Save Changes";
        document.title = "Edit Recipe | CookBook";
        api.getRecipe(editId).then(async (recipe) => {
            const me = await api.me();
            if (me.id !== recipe.owner_id) {
                showMessages(messages, "You can only edit your own recipes.");
                submitBtn.disabled = true;
                return;
            }
            fields.title.value = recipe.title;
            fields.description.value = recipe.description || "";
            fields.time.value = recipe.cooking_time;
            fields.servings.value = recipe.servings;
            fields.calories.value = recipe.calories ?? "";
            fields.devices.value = recipe.devices.join(", ");
            fields.allergens.value = recipe.allergens.join(", ");
            fields.ingredients.value = recipe.ingredients
                .map((i) => (i.quantity ? `${i.name}: ${i.quantity}` : i.name)).join("\n");
            fields.steps.value = recipe.instructions;
            existingImageUrl = recipe.image_url;
            showPreview(existingImageUrl);
        }).catch((error) => {
            showMessages(messages, error.message);
            submitBtn.disabled = true;
        });
    }

    form.addEventListener("input", (event) => event.target.classList.remove("invalid", "valid"));

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearFieldStates(form);
        const errors = [];
        const check = (input, ok, message) => {
            setFieldState(input, ok);
            if (!ok) errors.push(message);
        };
        const time = Number(fields.time.value);
        const servings = Number(fields.servings.value || 1);
        check(fields.title, fields.title.value.trim().length > 0, "Recipe name is required.");
        check(fields.time, Number.isInteger(time) && time > 0, "Cooking time must be a positive whole number of minutes.");
        check(fields.servings, Number.isInteger(servings) && servings > 0, "Servings must be a positive whole number.");
        if (fields.calories.value !== "") {
            const kcal = Number(fields.calories.value);
            check(fields.calories, Number.isInteger(kcal) && kcal >= 0, "Calories must be zero or more.");
        }
        check(fields.steps, fields.steps.value.trim().length > 0, "Please provide recipe steps.");
        if (errors.length) {
            showMessages(messages, errors);
            return;
        }

        submitBtn.disabled = true;
        showMessages(messages, "Saving…", "info");
        try {
            let imageUrl = existingImageUrl;
            if (imageInput.files[0]) imageUrl = (await api.uploadImage(imageInput.files[0])).url;

            const payload = {
                title: fields.title.value.trim(),
                description: fields.description.value.trim() || null,
                instructions: fields.steps.value.trim(),
                cooking_time: time,
                servings,
                calories: fields.calories.value === "" ? null : Number(fields.calories.value),
                devices: toList(fields.devices.value),
                allergens: toList(fields.allergens.value),
                image_url: imageUrl,
                ingredients: parseIngredients(fields.ingredients.value),
            };
            const saved = editId ? await api.updateRecipe(editId, payload) : await api.createRecipe(payload);
            toast(editId ? "Recipe updated" : "Recipe added", "success");
            window.location.href = `/recipes/${saved.id}`;
        } catch (error) {
            showMessages(messages, error.message);
            submitBtn.disabled = false;
        }
    });
}
