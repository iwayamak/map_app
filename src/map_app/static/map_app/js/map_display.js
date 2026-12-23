// Loaded before search, statistics and the two location dialogs.
window.MapDisplay = (function () {
    "use strict";

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/\"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function coerceBoolean(value, defaultValue) {
        if (typeof value === "boolean") return value;
        if (typeof value === "number") return value !== 0;
        if (typeof value === "string") {
            var normalized = value.trim().toLowerCase();
            if (normalized === "true" || normalized === "1" || normalized === "yes" || normalized === "on") return true;
            if (normalized === "false" || normalized === "0" || normalized === "no" || normalized === "off" || normalized === "") return false;
        }
        if (value === null || value === undefined) return defaultValue;
        return Boolean(value);
    }

    function readTerms(defaults) {
        var node = document.getElementById("map-domain-terms");
        if (!node || !node.textContent) return defaults;
        try {
            var parsed = JSON.parse(node.textContent);
            return Object.assign({}, defaults, parsed || {});
        } catch (error) {
            return defaults;
        }
    }

    return { escapeHtml, coerceBoolean, readTerms };
})();
