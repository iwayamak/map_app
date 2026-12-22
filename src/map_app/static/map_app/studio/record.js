// Replace the shortcuts before Django binds its calendar on window.load.
const recordForm = document.querySelector("body.change-form #content-main form");
if (recordForm) {
    for (const type of ["date", "time"]) {
        const selector = type === "date" ? ".vDateField" : ".vTimeField";
        for (const field of recordForm.querySelectorAll(selector)) {
            if (field.closest(".empty-form") || field.type !== "text") continue;
            const probe = document.createElement("input");
            probe.type = type;
            probe.value = field.value;
            if (probe.type !== type || probe.value !== field.value) continue;
            field.classList.remove("vDateField", "vTimeField");
            field.type = type;
            if (type === "time") field.step = "1";
            field.classList.add("portal-admin-date-input");
            const quick = document.createElement("button");
            quick.type = "button";
            quick.className = "portal-admin-date-quick-button";
            quick.textContent = type === "date" ? "今日" : "現在";
            quick.addEventListener("click", () => {
                const now = new Date();
                const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString();
                field.value = type === "date" ? local.slice(0, 10) : local.slice(11, 19);
                for (const name of ["input", "change"]) field.dispatchEvent(new Event(name, {bubbles:true}));
                field.focus();
            });
            field.after(quick);
        }
    }
    const heading = recordForm.querySelector(".column-item")?.textContent.trim();
    if (heading) {
        const group = recordForm.querySelector("#activitylogitem_set-group");
        group?.querySelectorAll("td.field-item").forEach(cell => cell.dataset.label = heading);
    }
}
