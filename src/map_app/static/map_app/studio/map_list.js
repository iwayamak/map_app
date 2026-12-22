// Use the server's existing query strings, permissions and change handlers.
document.addEventListener("DOMContentLoaded", () => {
    const list = document.querySelector("body.change-list #changelist");
    const form = list?.querySelector(".changelist-form-container");
    if (!form) return;
    const bar = document.createElement("div");
    bar.className = "studio-actions";
    const tools = document.querySelector("#content-main .object-tools");
    if (tools) bar.append(tools);
    for (const sort of list.querySelectorAll("#result_list th.sorted .sortoptions")) {
        sort.parentElement.querySelector(".text")?.after(sort);
    }
    const filter = list.querySelector("#changelist-filter");
    if (filter) {
        for (const group of filter.querySelectorAll(".list-filter-dropdown")) {
            const select = group.querySelector("select");
            const heading = group.querySelector("h3");
            if (!select || !heading) continue;
            const title = heading.textContent.trim().replace(/\s*で絞り込む$/, "");
            heading.textContent = title;
            select.setAttribute("aria-label", title);
            // Keep long place/tag lists searchable via the native picker.
            if (select.options.length > 6 || ![...select.options].every(o => o.value.startsWith("?"))) continue;
            const tabs = document.createElement("div");
            tabs.className = "studio-options";
            for (const option of select.options) {
                const link = document.createElement("a");
                link.href = option.value;
                link.textContent = option.textContent.trim();
                if (option.selected) link.setAttribute("aria-current", "true");
                tabs.append(link);
            }
            group.append(tabs);
            group.classList.add("has-options");
        }
        if (document.body.classList.contains("model-video")) compactVideoFilters(filter);
        bar.append(filter);
    }
    const search = form.querySelector("#toolbar");
    if (search) search.after(bar);
    else form.prepend(bar);
    list.classList.remove("filtered");
    list.classList.add("studio-list");
    const field = search?.querySelector("#searchbar");
    if (field && !field.placeholder) field.placeholder = document.querySelector("#content > h1")?.textContent.trim() + "を検索";
    for (const link of list.querySelectorAll(".admin-delete-x")) {
        link.textContent = "削除";
    }
});

// Keep Django's persisted sidebar state and existing keyboard handler.
document.addEventListener("DOMContentLoaded", () => {
    const button = document.getElementById("toggle-nav-sidebar");
    const links = document.querySelector("#header .admin-user-links");
    if (!button || !links) return;
    button.className = "admin-header-action studio-menu";
    button.type = "button";
    button.textContent = "メニュー";
    button.setAttribute("aria-controls", "nav-sidebar");
    const sync = () => button.setAttribute("aria-expanded", String(document.getElementById("main").classList.contains("shifted")));
    sync();
    button.addEventListener("click", sync);
    links.prepend(button);
});

function compactVideoFilters(filter) {
    const groups = [...filter.querySelectorAll(".list-filter-dropdown")];
    const status = groups.find(group => group.querySelector('option[value*="processing_status__exact="]'));
    if (!status || groups.length < 2) return;
    const toggle = document.createElement("button");
    toggle.className = "studio-refine";
    toggle.type = "button";
    const panel = document.createElement("div");
    panel.id = "studio-video-filters";
    panel.hidden = true;
    toggle.setAttribute("aria-controls", panel.id);
    toggle.setAttribute("aria-expanded", "false");
    const chips = document.createElement("div");
    chips.className = "studio-active-filters";
    for (const group of groups) {
        if (group === status) continue;
        const select = group.querySelector("select");
        if (!select) continue;
        group.querySelector(".studio-options")?.remove();
        group.classList.remove("has-options");
        panel.append(group);
        if (select.selectedIndex <= 0 || !select.options[0].value.startsWith("?")) continue;
        const chip = document.createElement("a");
        chip.href = select.options[0].value;
        const label = select.getAttribute("aria-label") + " " + select.selectedOptions[0].textContent.trim();
        chip.textContent = label + " ×";
        chip.setAttribute("aria-label", label + " の条件を解除");
        chips.append(chip);
    }
    toggle.textContent = chips.childElementCount ? "絞り込み (" + chips.childElementCount + ")" : "絞り込み";
    const show = open => {
        toggle.setAttribute("aria-expanded", String(open));
        panel.hidden = !open;
    };
    toggle.addEventListener("click", () => show(panel.hidden));
    filter.addEventListener("keydown", event => {
        if (event.key === "Escape" && !panel.hidden) {
            show(false);
            toggle.focus();
        }
    });
    const all = status.querySelector("select option");
    if (all) all.textContent = "すべての状態";
    const reset = filter.querySelector("#changelist-filter-clear a");
    if (reset) {
        reset.closest("h3")?.remove();
        reset.textContent = "すべて解除";
        reset.classList.add("studio-reset");
        chips.append(reset);
    }
    filter.classList.add("studio-video");
    filter.prepend(status, toggle);
    if (chips.childElementCount) filter.append(chips);
    filter.append(panel);
}

// Select2 creates a new search input on each open, including newly added rows.
document.addEventListener("DOMContentLoaded", () => {
    const $ = window.django?.jQuery;
    if (!$) return;
    $(document).on("select2:open", "select.admin-autocomplete", function () {
        const input = document.querySelector("body > .select2-container--open .select2-search--dropdown input");
        if (!input) return;
        const label = this.labels?.[0]?.textContent || this.closest("fieldset")?.querySelector("legend")?.textContent;
        const title = this.closest("td.field-item")?.dataset.label || label?.trim().replace(/[:：]$/, "");
        input.placeholder = title ? title + "を検索" : "候補を検索";
        input.setAttribute("aria-label", input.placeholder);
    });
});
