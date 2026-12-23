// Use the server's existing query strings, permissions and change handlers.
document.addEventListener("DOMContentLoaded", () => {
    const list = document.querySelector("body.change-list #changelist");
    const form = list?.querySelector(".changelist-form-container");
    if (!form) return;
    const empty = list.querySelector(".video-admin-empty");
    if (empty) empty.textContent = "動画はありません。";
    const bar = document.createElement("div");
    bar.className = "studio-actions";
    const tools = document.querySelector("#content-main .object-tools");

    if (document.body.matches(".model-user, .model-domainfielddefinition")) {
        list.querySelector("#result_list")?.classList.add("studio-cards");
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
            if (select.options.length <= 1 && !select.value.replace(/^\?/, "") && !location.search) {
                group.remove();
                continue;
            }
            // Use short choice rows for account filters and video status.
            if (!document.body.classList.contains("app-auth") && !group.querySelector('option[value*="processing_status__exact="]')) continue;
            if (select.options.length > 6 || ![...select.options].every(o => o.value.startsWith("?"))) continue;
            const tabs = document.createElement("div");
            tabs.className = "studio-options";
            for (const option of select.options) {
                const link = document.createElement("a");
                link.href = option.value;
                link.textContent = option.textContent.trim();
                if (link.textContent === "全て") link.textContent = "すべて";
                if (link.textContent === "-" && option.value.includes("__isnull=True")) link.textContent = "未設定";
                if (option.selected) link.setAttribute("aria-current", "true");
                tabs.append(link);
            }
            group.append(tabs);
            group.classList.add("has-options");
        }
        installFilters(bar, filter);
    }
    if (tools) bar.append(tools);
    const search = form.querySelector("#toolbar");
    if (search) {
        search.after(bar);
        if (!tools?.querySelector("li + li")) bar.prepend(search);
    } else form.prepend(bar);
    list.classList.remove("filtered");
    list.classList.add("studio-list");
    const field = search?.querySelector("#searchbar");
    if (field && !field.placeholder) field.placeholder = document.querySelector("#content > h1")?.textContent.trim() + "を検索";
    for (const link of list.querySelectorAll(".admin-delete-x")) {
        link.textContent = "削除";
    }
});

function installFilters(bar, filter) {
    const groups = [...filter.querySelectorAll(".list-filter-dropdown")];
    const status = groups.find(group => group.querySelector('option[value*="processing_status__exact="]'));
    const options = groups.filter(group => group !== status);
    // Keep video processing status directly accessible, including on phones.
    if (status) {
        const all = status.querySelector("select option");
        if (all) all.textContent = "すべての状態";
        const firstTab = status.querySelector(".studio-options a");
        if (firstTab) firstTab.textContent = "すべての状態";
        bar.append(status);
    }
    if (!options.length && !filter.querySelector("details, #changelist-filter-clear a, ul a")) {
        filter.hidden = true;
        return;
    }
    const toggle = document.createElement("button");
    toggle.className = "studio-refine";
    toggle.type = "button";
    const panel = filter;
    panel.hidden = true;
    toggle.setAttribute("aria-controls", panel.id);
    toggle.setAttribute("aria-expanded", "false");
    const chips = document.createElement("div");
    chips.className = "studio-active-filters";
    for (const group of options) {
        const select = group.querySelector("select");
        if (!select) continue;
        if (select.selectedIndex <= 0 || !select.options[0].value.startsWith("?")) continue;
        const chip = document.createElement("a");
        chip.href = select.options[0].value;
        const label = select.getAttribute("aria-label") + " " + select.selectedOptions[0].textContent.trim();
        chip.textContent = label + " ×";
        chip.setAttribute("aria-label", label + " の条件を解除");
        chips.append(chip);
    }
    toggle.textContent = chips.childElementCount ? "フィルター (" + chips.childElementCount + ")" : "フィルター";
    const show = open => {
        toggle.setAttribute("aria-expanded", String(open));
        panel.hidden = !open;
    };
    toggle.addEventListener("click", () => show(panel.hidden));
    document.addEventListener("click", event => {
        if (!panel.hidden && !panel.contains(event.target) && !toggle.contains(event.target)) show(false);
    });
    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && !panel.hidden) {
            show(false);
            toggle.focus();
        }
    });
    const reset = filter.querySelector("#changelist-filter-clear a");
    if (reset) {
        reset.closest("h3")?.remove();
        reset.textContent = "すべて解除";
        reset.classList.add("studio-reset");
        chips.append(reset);
    }
    // Leave the original selects and their query-string handlers intact.
    bar.append(toggle);
    if (chips.childElementCount) bar.append(chips);
    bar.append(panel);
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
