// Use the server's existing query strings, permissions and change handlers.
document.addEventListener("DOMContentLoaded", () => {
    const list = document.querySelector("body.change-list #changelist");
    const form = list?.querySelector(".changelist-form-container");
    if (!form) return;
    const bar = document.createElement("div");
    bar.className = "studio-actions";
    const tools = document.querySelector("#content-main .object-tools");
    if (tools) bar.append(tools);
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
