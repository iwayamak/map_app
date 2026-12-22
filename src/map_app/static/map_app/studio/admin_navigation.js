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

// Keep the named select as the only submitted field, including popup additions.
function setupStudioChoices(select) {
    const permissions = select.name !== "groups";
    const title = permissions ? (select.name === "permissions" ? "権限" : "個別の権限") : "グループ";
    const label = document.querySelector('legend[for="' + select.id + '"]');
    const help = document.getElementById(select.id + "_helptext");
    const panel = document.createElement("div");
    panel.className = "studio-choices";
    panel.setAttribute("role", "group");
    panel.setAttribute("aria-label", title);
    panel.innerHTML = '<div class="choice-tools"><input type="search"><button type="button" aria-pressed="false">選択中のみ</button><output></output></div><div class="choice-items"></div><p hidden></p>';
    const search = panel.querySelector("input");
    const chosen = panel.querySelector("button");
    const count = panel.querySelector("output");
    const items = panel.querySelector(".choice-items");
    const empty = panel.querySelector("p");
    search.placeholder = title + "を検索";
    search.setAttribute("aria-label", search.placeholder);
    search.addEventListener("keydown", event => {
        if (event.key === "Enter") event.preventDefault();
    });
    const verbs = {add: "追加", change: "変更", delete: "削除", view: "閲覧"};
    const names = new Map(Object.entries({
        "Admin Interface": "表示設定", Theme: "テーマ", asset: "添付ファイル", authenticator: "認証情報",
        "google binding": "Google連携", "home image preview": "トップ画像プレビュー",
        "image preparation failure": "画像準備エラー", "mail challenge": "メール認証",
        "map preview": "マッププレビュー", "media deletion": "メディア削除",
        "media import job": "メディア取込処理", "portal layout settings": "レイアウト設定",
        "presentation audio job": "音声生成処理", "request limit": "リクエスト制限",
        "trusted browser": "信頼済みブラウザー", "video upload": "動画アップロード"
    }));
    let choices = [];
    function update() {
        const query = search.value.trim().toLowerCase();
        const only = chosen.getAttribute("aria-pressed") === "true";
        let visible = 0;
        for (const {option, box, row, text} of choices) {
            box.checked = option.selected;
            row.hidden = (only && !option.selected) || !text.includes(query);
            if (!row.hidden) visible++;
        }
        count.textContent = select.selectedOptions.length + "件選択中";
        empty.hidden = visible !== 0;
        empty.textContent = choices.length ? "条件に一致する項目はありません" : title + "がありません";
        search.hidden = chosen.hidden = choices.length < 2;
    }
    function build() {
        items.replaceChildren();
        choices = Array.from(select.options, option => {
            const row = document.createElement("label");
            const box = document.createElement("input");
            box.type = "checkbox";
            box.disabled = option.disabled;
            let text = option.text;
            if (permissions) {
                const parts = text.split(" | ");
                const match = parts[2]?.match(/^Can (add|change|delete|view) /);
                if (match && parts.length === 3) {
                    text = parts.slice(0, 2).map(part => names.get(part) || part).join(" › ") + " ／ " + verbs[match[1]];
                }
            }
            row.append(box, document.createTextNode(text));
            items.append(row);
            box.addEventListener("change", () => {
                option.selected = box.checked;
                select.dispatchEvent(new Event("change", {bubbles: true}));
            });
            return {option, box, row, text: (text + " " + option.text).toLowerCase()};
        });
        update();
    }
    build();
    search.addEventListener("input", update);
    chosen.addEventListener("click", () => {
        chosen.setAttribute("aria-pressed", String(chosen.getAttribute("aria-pressed") !== "true"));
        update();
    });
    select.addEventListener("change", update);
    select.form?.addEventListener("reset", () => setTimeout(update));
    window.addEventListener("pageshow", update);
    new MutationObserver(build).observe(select, {childList: true, subtree: true, characterData: true});
    select.after(panel);
    select.classList.remove("selectfilter", "selectfilterstacked");
    select.hidden = true;
    if (label) label.textContent = title;
    if (help) help.textContent = permissions ? "チェックした権限が保存時に付与されます。" : "所属グループの権限も適用されます。";
}

document.addEventListener("DOMContentLoaded", () => {
    for (const select of document.querySelectorAll('body.app-auth #content select[multiple]:is(#id_groups,#id_permissions,#id_user_permissions):not(:disabled)')) {
        setupStudioChoices(select);
    }
    for (const node of document.querySelectorAll("#content > h1, .object-tools a.addlink, .breadcrumbs a")) {
        if (!node.childElementCount) node.textContent = node.textContent.trim().replace(/\s+を(追加|変更)$/, "を$1");
    }
    // Skip the app grouping only on model pages, as in the portal.
    const group = document.querySelector(".breadcrumbs a:is([href='/admin/auth/'], [href='/admin/map_app/'], [href='/admin/admin_interface/'])");
    if (group && group.nextSibling?.nodeType === Node.TEXT_NODE) {
        group.nextSibling.data = group.nextSibling.data.replace(/^\s*›\s*/, "");
        group.remove();
    }
    const history = document.getElementById("change-history");
    if (history) {
        const message = history.querySelector(":scope > p");
        if (message?.textContent.includes("変更履歴がありません")) message.textContent = "まだ変更履歴はありません。";
    }
    for (const link of document.querySelectorAll("body.delete-confirmation #content .cancel-link")) link.textContent = "キャンセル";
    for (const img of document.querySelectorAll('#result_list tbody img[src*="/icon-"][alt]')) {
        if (!/^(True|False|Unknown)$/.test(img.alt)) continue;
        const badge = document.createElement("span");
        badge.className = "studio-boolean" + (img.alt === "True" ? " enabled" : "");
        badge.textContent = img.alt === "Unknown" ? "未設定" : img.alt === "True" ? "あり" : "なし";
        img.replaceWith(badge);
    }
});
