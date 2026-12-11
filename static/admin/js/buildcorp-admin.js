/* ==========================================================================
   BUILDCORP · PANEL DE ADMINISTRACIÓN ACCESIBLE
   Preferencias de accesibilidad, persistencia y mejoras de formularios.
   ========================================================================== */
"use strict";

(function () {
    const FONT_STEPS = [90, 100, 110, 120, 130, 140, 160];
    const STORAGE = {
        font: "buildcorp.a11y.font",
        contrast: "buildcorp.a11y.contrast",
        motion: "buildcorp.a11y.motion",
        theme: "theme",
    };

    const root = document.documentElement;
    const live = document.getElementById("bc-live-region");

    function safeGet(key) {
        try {
            return window.localStorage.getItem(key);
        } catch (error) {
            return null;
        }
    }

    function safeSet(key, value) {
        try {
            window.localStorage.setItem(key, value);
        } catch (error) {
            /* Sin almacenamiento: la preferencia dura solo esta visita. */
        }
    }

    function announce(message) {
        if (!live) {
            return;
        }
        live.textContent = "";
        window.setTimeout(function () {
            live.textContent = message;
        }, 30);
    }

    function currentFont() {
        const stored = parseInt(safeGet(STORAGE.font), 10);
        return FONT_STEPS.indexOf(stored) !== -1 ? stored : 100;
    }

    function currentContrast() {
        return safeGet(STORAGE.contrast) === "true";
    }

    function currentMotion() {
        return safeGet(STORAGE.motion) === "reduce";
    }

    function prefersDark() {
        return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    }

    function effectiveThemeIsDark() {
        const theme = root.getAttribute("data-theme") || safeGet(STORAGE.theme) || "auto";
        if (theme === "dark") {
            return true;
        }
        if (theme === "light") {
            return false;
        }
        return prefersDark();
    }

    function applyFont(value) {
        root.setAttribute("data-a11y-font", String(value));
        safeSet(STORAGE.font, String(value));
        const output = document.getElementById("a11y-font-value");
        if (output) {
            output.textContent = value + "%";
        }
    }

    function applyContrast(enabled) {
        if (enabled) {
            root.setAttribute("data-a11y-contrast", "true");
        } else {
            root.removeAttribute("data-a11y-contrast");
        }
        safeSet(STORAGE.contrast, enabled ? "true" : "false");
        document.querySelectorAll('[data-a11y-action="contrast"]').forEach(function (button) {
            button.setAttribute("aria-pressed", enabled ? "true" : "false");
        });
    }

    function applyMotion(reduced) {
        if (reduced) {
            root.setAttribute("data-a11y-motion", "reduce");
        } else {
            root.removeAttribute("data-a11y-motion");
        }
        safeSet(STORAGE.motion, reduced ? "reduce" : "normal");
        document.querySelectorAll('[data-a11y-action="motion"]').forEach(function (button) {
            button.setAttribute("aria-pressed", reduced ? "true" : "false");
        });
    }

    function applyTheme(dark) {
        const theme = dark ? "dark" : "light";
        root.setAttribute("data-theme", theme);
        safeSet(STORAGE.theme, theme);
        document.querySelectorAll('[data-a11y-action="theme"]').forEach(function (button) {
            button.setAttribute("aria-pressed", dark ? "true" : "false");
        });
    }

    function syncControls() {
        const font = currentFont();
        applyFont(font);

        const contrast = currentContrast();
        document.querySelectorAll('[data-a11y-action="contrast"]').forEach(function (button) {
            button.setAttribute("aria-pressed", contrast ? "true" : "false");
        });
        if (contrast) {
            root.setAttribute("data-a11y-contrast", "true");
        }

        const motion = currentMotion();
        document.querySelectorAll('[data-a11y-action="motion"]').forEach(function (button) {
            button.setAttribute("aria-pressed", motion ? "true" : "false");
        });
        if (motion) {
            root.setAttribute("data-a11y-motion", "reduce");
        }

        const dark = effectiveThemeIsDark();
        document.querySelectorAll('[data-a11y-action="theme"]').forEach(function (button) {
            button.setAttribute("aria-pressed", dark ? "true" : "false");
        });
    }

    function handleAction(action) {
        if (action === "font-up") {
            const index = FONT_STEPS.indexOf(currentFont());
            const next = FONT_STEPS[Math.min(index + 1, FONT_STEPS.length - 1)];
            applyFont(next);
            announce("Tamaño del texto: " + next + " por ciento.");
        } else if (action === "font-down") {
            const index = FONT_STEPS.indexOf(currentFont());
            const next = FONT_STEPS[Math.max(index - 1, 0)];
            applyFont(next);
            announce("Tamaño del texto: " + next + " por ciento.");
        } else if (action === "font-reset") {
            applyFont(100);
            announce("Tamaño del texto restablecido al cien por ciento.");
        } else if (action === "contrast") {
            const next = !currentContrast();
            applyContrast(next);
            announce(next ? "Alto contraste activado." : "Alto contraste desactivado.");
        } else if (action === "motion") {
            const next = !currentMotion();
            applyMotion(next);
            announce(next ? "Movimiento reducido activado." : "Movimiento reducido desactivado.");
        } else if (action === "theme") {
            const next = !effectiveThemeIsDark();
            applyTheme(next);
            announce(next ? "Tema oscuro activado." : "Tema claro activado.");
        }
    }

    document.querySelectorAll("[data-a11y-action]").forEach(function (button) {
        button.addEventListener("click", function () {
            handleAction(button.getAttribute("data-a11y-action"));
        });
    });

    /* Mantiene sincronizado el estado cuando el sistema cambia de tema y la
       preferencia está en modo automático. */
    if (window.matchMedia) {
        const media = window.matchMedia("(prefers-color-scheme: dark)");
        const onChange = function () {
            const theme = root.getAttribute("data-theme") || "auto";
            if (theme === "auto") {
                document.querySelectorAll('[data-a11y-action="theme"]').forEach(function (button) {
                    button.setAttribute("aria-pressed", prefersDark() ? "true" : "false");
                });
            }
        };
        if (media.addEventListener) {
            media.addEventListener("change", onChange);
        } else if (media.addListener) {
            media.addListener(onChange);
        }
    }

    syncControls();

    /* ------------------------------------------------------------------
       Mejoras de formularios: visibilidad de contraseña, asociación de
       errores y ayudas con los campos correspondientes.
       ------------------------------------------------------------------ */
    document.querySelectorAll("[data-password-toggle]").forEach(function (button) {
        const targetId = button.getAttribute("aria-controls");
        const input = targetId ? document.getElementById(targetId) : null;
        if (!input) {
            return;
        }
        const label = button.querySelector("[aria-hidden]");
        button.addEventListener("click", function () {
            const show = input.getAttribute("type") === "password";
            input.setAttribute("type", show ? "text" : "password");
            button.setAttribute("aria-pressed", show ? "true" : "false");
            if (label) {
                label.textContent = show ? "Ocultar" : "Mostrar";
            }
            announce(show ? "Contraseña visible." : "Contraseña oculta.");
            input.focus();
        });
    });

    let errorCounter = 0;
    document.querySelectorAll(".errorlist").forEach(function (list) {
        const container = list.closest(".form-row, .bc-field, fieldset, form");
        if (!container) {
            return;
        }
        const control = container.querySelector(
            "input:not([type='hidden']):not([type='submit']):not([type='button']), select, textarea"
        );
        if (!control) {
            return;
        }
        if (!list.id) {
            errorCounter += 1;
            list.id = "bc-error-" + errorCounter;
        }
        control.setAttribute("aria-invalid", "true");
        const describedBy = (control.getAttribute("aria-describedby") || "")
            .split(/\s+/)
            .filter(Boolean);
        if (describedBy.indexOf(list.id) === -1) {
            describedBy.push(list.id);
            control.setAttribute("aria-describedby", describedBy.join(" "));
        }
    });

    document.querySelectorAll(".help[id]").forEach(function (help) {
        const id = help.getAttribute("id") || "";
        const match = id.match(/^(.+)_helptext$/);
        if (!match) {
            return;
        }
        const control = document.getElementById(match[1]);
        if (!control || control.getAttribute("aria-describedby")) {
            return;
        }
        control.setAttribute("aria-describedby", id);
    });

    /* Lleva el foco al resumen de errores del inicio de sesión. */
    const errorSummary = document.getElementById("login-error-summary");
    if (errorSummary) {
        errorSummary.focus();
    }

    /* Sincroniza aria-expanded del botón que muestra u oculta la barra
       lateral. Django actualiza el atributo en <nav>, no en el botón. */
    const navToggle = document.getElementById("toggle-nav-sidebar");
    const navSidebar = document.getElementById("nav-sidebar");
    if (navToggle && navSidebar) {
        const syncNavToggle = function () {
            const expanded = navSidebar.getAttribute("aria-expanded") !== "false";
            navToggle.setAttribute("aria-expanded", expanded ? "true" : "false");
        };
        syncNavToggle();
        navToggle.addEventListener("click", syncNavToggle);
    }
})();
