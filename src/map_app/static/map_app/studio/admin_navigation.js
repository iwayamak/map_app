// Reuse Django's original sidebar button and its saved visibility preference.
document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("nav-sidebar");
    const button = document.getElementById("toggle-nav-sidebar");
    // Password screens supply their own userlinks block. Retain the POST form.
    const tools = document.querySelector("#header #user-tools");
    const links = tools?.querySelector(".admin-user-links") || tools;
    if (tools && links === tools) {
        tools.classList.add("admin-user-links");
        tools.querySelector("#logout-form button")?.classList.add("admin-header-action");
        for (const node of [...tools.childNodes]) {
            if (node.nodeType === Node.TEXT_NODE) node.remove();
        }
    }
    if (!sidebar || !button || !links) return;
    button.className = "admin-header-action studio-menu";
    button.type = "button";
    button.textContent = "メニュー";
    button.setAttribute("aria-controls", sidebar.id);
    const sync = () => button.setAttribute("aria-expanded", String(document.getElementById("main").classList.contains("shifted")));
    sync();
    button.addEventListener("click", sync);
    links.prepend(button);
});

// The map theme restores its collapsed sections on load. Use its existing
// caption handler when present so saved choices keep working.
window.addEventListener("load", () => {
    for (const caption of document.querySelectorAll("#nav-sidebar .module caption")) {
        const section = caption.closest(".module");
        const label = caption.querySelector(".section");
        const rows = caption.closest("table").tBodies[0];
        if (!label || !rows) continue;
        const key = "studio-nav:" + label.pathname;
        const nativeToggle = typeof caption.onclick === "function";
        if (!nativeToggle) {
            try { section.classList.toggle("collapsed", localStorage.getItem(key) === "1"); } catch {}
        }
        const toggle = document.createElement("button");
        toggle.type = "button";
        toggle.className = "studio-fold";
        toggle.setAttribute("aria-label", label.textContent.trim() + "のメニューを開閉");
        const update = () => {
            const closed = section.classList.contains("collapsed");
            toggle.setAttribute("aria-expanded", String(!closed));
            toggle.textContent = closed ? "+" : "−";
        };
        toggle.addEventListener("click", event => {
            event.stopPropagation();
            if (nativeToggle) caption.click();
            else {
                const closed = section.classList.toggle("collapsed");
                try { localStorage.setItem(key, closed ? "1" : "0"); } catch {}
            }
            update();
        });
        caption.addEventListener("click", update);
        caption.append(toggle);
        update();
    }
});

// Keep the original form controls, sort links and labels in the editable list.
document.addEventListener("DOMContentLoaded", () => {
    const table = document.querySelector("body.model-portallink #result_list");
    if (!table?.tHead) return;
    const labels = Array.from(table.tHead.rows[0].cells, cell =>
        cell.querySelector(".text")?.textContent.trim() || "");
    for (const row of table.tBodies[0]?.rows || []) {
        for (const cell of row.cells) cell.dataset.label = labels[cell.cellIndex] || "";
    }
    table.classList.add("studio-editable-list");
});

const studioAccount = document.querySelector("#header details.studio-account");
if (studioAccount) {
    const closeOutside = event => {
        if (studioAccount.open && !studioAccount.contains(event.target)) studioAccount.open = false;
    };
    document.addEventListener("click", closeOutside);
    document.addEventListener("focusin", closeOutside);
    studioAccount.addEventListener("keydown", event => {
        if (event.key === "Escape" && studioAccount.open) {
            studioAccount.open = false;
            studioAccount.querySelector("summary").focus();
        }
    });
}
