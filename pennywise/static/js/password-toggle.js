"use strict";

function initialisePasswordToggles() {
    document.querySelectorAll("[data-password-target]")
        .forEach((button) => {

            const password = document.getElementById(
                button.dataset.passwordTarget
            );

            if (!password) return;

            const eye = button.querySelector(".eye-icon");
            const eyeOff = button.querySelector(".eye-off-icon");

            button.removeAttribute("hidden");

            button.addEventListener("click", () => {
                const show = password.type === "password";

                password.type = show ? "text" : "password";

                button.setAttribute(
                    "aria-label",
                    show ? "Hide password" : "Show password"
                );

                button.setAttribute(
                    "aria-pressed",
                    String(show)
                );

                if (eye) {
                    eye.toggleAttribute("hidden", show);
                }

                if (eyeOff) {
                    eyeOff.toggleAttribute("hidden", !show);
                }
            });
        });
}

if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        initialisePasswordToggles
    );
} else {
    initialisePasswordToggles();
}