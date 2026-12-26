"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const typeInputs = document.querySelectorAll(
        'input[name="type"]'
    );

    const categorySelect = document.getElementById("category");
    const descriptionInput = document.getElementById("description");

    if (!categorySelect || !typeInputs.length) {
        return;
    }

    const categories = JSON.parse(
        categorySelect.dataset.categories
    );

    function updateCategories() {
        const selectedType = document.querySelector(
            'input[name="type"]:checked'
        );

        if (!selectedType) {
            return;
        }

        const type = selectedType.value;
        const previousCategory = categorySelect.value;
        const allowedCategories = categories[type] || [];

        categorySelect.replaceChildren();

        allowedCategories.forEach((category) => {
            const option = document.createElement("option");

            option.value = category;
            option.textContent = category;

            categorySelect.appendChild(option);
        });

        if (allowedCategories.includes(previousCategory)) {
            categorySelect.value = previousCategory;
        } else if (allowedCategories.length > 0) {
            categorySelect.value = allowedCategories[0];
        }

        if (descriptionInput) {
            descriptionInput.placeholder =
                type === "income"
                    ? "e.g. Monthly salary"
                    : "e.g. Weekly groceries";
        }
    }

    typeInputs.forEach((input) => {
        input.addEventListener("change", updateCategories);
    });

    updateCategories();
});