// Only loaded on the two studio hosts.
document.addEventListener("DOMContentLoaded", () => {
    // Sortable2 binds its page actions by form ID, even with actions disabled.
    // Keep the table and its enclosing CSRF form intact for row dragging.
    const tags = document.querySelector("body.model-tag #changelist-form");
    if (tags && !tags.querySelector('select[name="action"]')) {
        tags.id = "studio-tag-list";
        // A successful drop also asks Django to reset a non-existent checkbox column.
        const actions = window.Actions;
        if (actions && !tags.querySelector("#action-toggle")) {
            window.Actions = (rows, ...args) => rows.length ? actions(rows, ...args) : undefined;
        }
    }

    const list = document.querySelector("#changelist");
    if (list && !list.querySelector("#result_list, .errornote, .video-admin-card") &&
        list.querySelector(".paginator") && !list.querySelector(".results tbody tr")) {
        list.querySelector(".video-admin-empty")?.remove();
        const empty = document.createElement("p");
        empty.className = "studio-empty";
        empty.textContent = location.search ? "条件に一致するデータはありません。" : "まだデータがありません。";
        list.querySelector(".paginator").before(empty);
    }
    const labels = {change: "編集", add: "追加", view: "詳細", delete: "削除"};
    for (const [action, label] of Object.entries(labels)) {
        for (const link of document.querySelectorAll(`#content .${action}-related`)) {
            if (link.closest("#activitylog_form")) continue;
            link.classList.add("studio-related");
            link.dataset.action = label;
            link.setAttribute("aria-label", link.title || label);
        }
    }
    // Keep Django's index, select_across, CSRF and confirmation flow intact.
    for (const button of document.querySelectorAll('#changelist-form .actions button[name="index"]')) {
        if (button.textContent.trim() === "Run") button.textContent = "実行";
        const bar = button.closest(".actions");
        const form = button.form;
        const select = bar.querySelector('select[name="action"]');
        if (!select || !form || !form.querySelector(".action-select")) continue;
        const choices = Array.from(select.options).filter(option => option.value);
        if (choices.length !== 1 || choices[0].value !== "delete_selected" ||
            select.disabled || choices[0].disabled) continue;

        (select.closest("label") || select).hidden = true;
        select.required = false;
        select.value = "";
        button.classList.add("selection-delete");
        button.textContent = "選択した項目を削除";
        const sync = () => {
            button.disabled = !form.querySelector(".action-select:checked:not(:disabled)");
        };
        form.addEventListener("change", sync);
        form.addEventListener("click", event => {
            if (event.target.closest(".actions .clear a")) queueMicrotask(sync);
        });
        window.addEventListener("pageshow", () => {
            select.value = "";
            sync();
        });
        sync();
        // Only this submitter may request deletion, never an inline Save.
        form.addEventListener("submit", event => {
            select.value = event.submitter === button ? "delete_selected" : "";
            if (event.submitter === button && button.disabled) event.preventDefault();
        });
    }
    const captions = new Map(Object.entries({
        "Admin Interface": "表示設定", Themes: "テーマ", "Themeを変更": "テーマの変更",
        "Themeを追加": "テーマを追加", Environment: "環境", "Language chooser": "言語の選択",
        Logo: "ロゴ", Favicon: "ファビコン", Title: "タイトル", Header: "ヘッダー",
        "Breadcrumbs / Module headers": "パンくず・見出し", "Generic Links": "リンク",
        "Save Buttons": "保存ボタン", "Delete Buttons": "削除ボタン", "Navigation Bar": "ナビゲーション",
        "Related Modal": "関連項目のダイアログ", "Form Controls": "入力欄", "List Filter": "絞り込み",
        "Change Form": "編集画面", Inlines: "関連項目", "Recent Actions": "最近行った操作",
    }));
    for (const el of document.querySelectorAll(".model-theme :is(#content > h1, .fieldset-heading, .object-tools a), .breadcrumbs a[href^='/admin/admin_interface/']")) {
        const title = captions.get(el.textContent.trim());
        if (title && !el.childElementCount) el.textContent = title;
    }
    if (document.body.classList.contains("model-theme")) {
        const rows = document.querySelectorAll("#theme_form .submit-row");
        if (rows.length === 2 && rows[1].querySelector('[name="_save"]')) rows[0].remove();
        const fields = new Map(Object.entries({
            "Color": "色", "Display": "表示内容", "Control": "選択方法", "Visible": "表示する",
            "Visible in header (marker and name)": "ヘッダーにマークと名前を表示",
            "Visible in favicon (marker)": "ファビコンにマークを表示",
            "Max width": "最大幅", "Max height": "最大の高さ", "Rounded corners": "角を丸くする",
            "Background color": "背景色", "Background selected color": "選択時の背景色",
            "Background hover color": "カーソルを合わせたときの背景色", "Background opacity": "背景の不透明度",
            "Text color": "文字色", "Link color": "リンク色", "Link hover color": "カーソルを合わせたときのリンク色",
            "Link active color": "押下時のリンク色", "Link selected color": "選択時のリンク色",
            "Foldable apps": "メニューを折りたたむ", "Close button visible": "閉じるボタンを表示",
            "Sticky submit": "保存ボタンを固定", "Sticky pagination": "ページ切り替えを固定",
            "Highlight active": "適用中の条件を強調", "Use dropdown": "選択欄を使う",
            "Sticky position": "表示位置を固定", "Quick remove links for active filters at top of sidebar": "条件を解除するリンクを上部に表示",
            "Fieldsets as tabs": "入力欄をタブで表示", "Inlines as tabs": "関連項目をタブで表示",
            "Collapsible stacked inlines": "縦並びの関連項目を折りたたみ可能にする",
            "Collapsible stacked inlines collapsed": "縦並びの関連項目を最初は閉じる",
            "Collapsible tabular inlines": "表形式の関連項目を折りたたみ可能にする",
            "Collapsible tabular inlines collapsed": "表形式の関連項目を最初は閉じる",
            "Default Select": "標準", "Minimal Select": "簡易", "code": "言語コード",
            "Leave blank to use the default Django logo": "未指定の場合は標準ロゴを表示します。"
        }));
        for (const node of document.querySelectorAll("#theme_form label, #theme_form legend, #theme_form .help div, #theme_form option[value]")) {
            const key = node.textContent.trim().replace(/:$/, "");
            const label = fields.get(key) || captions.get(key);
            if (label && !node.childElementCount) node.textContent = label;
        }
        for (const node of document.querySelectorAll("#content > p, #content li, .breadcrumbs")) {
            for (const child of node.childNodes) {
                if (child.nodeType === Node.TEXT_NODE) child.data = child.data.replace(/\bThemes?\b/g, "テーマ");
            }
        }
    }
    const confirm = document.querySelector("body.delete-confirmation #content");
    if (confirm) {
        const submit = confirm.querySelector('input[type="submit"]');
        if (submit) {
            confirm.querySelector("h1").textContent = "削除の確認";
            submit.value = "削除する";
            if (document.body.classList.contains("delete-selected-confirmation")) {
                const message = confirm.querySelector(":scope > p");
                if (message) message.textContent = "選択したデータと以下の関連項目を削除します。この操作は取り消せません。";
            }
            for (const heading of confirm.querySelectorAll(":scope > h2")) {
                if (heading.textContent.trim() === "オブジェクト") heading.textContent = "削除される項目";
            }
            for (const item of confirm.querySelectorAll("#deleted-objects li")) {
                if (!item.childElementCount) {
                    item.textContent = item.textContent.replace(/^Location-tag の関連: Location_tags object \((\d+)\)$/, "場所とタグの関連（ID $1）");
                }
            }
        }
    }
    // Label the original cells so mobile cards retain sorting and selection.
    const table = document.querySelector("body:is(.model-user,.model-domainfielddefinition) #result_list");
    if (table) {
        const titles = Array.from(table.querySelectorAll("thead th"), th =>
            th.querySelector(".text")?.textContent.trim() || "");
        for (const row of table.tBodies[0]?.rows || []) {
            for (const cell of row.cells) cell.dataset.label = titles[cell.cellIndex];
        }
        table.classList.add("studio-cards");
    }
});
window.addEventListener("load", () => {
    const button = document.querySelector("#geocoding-wrapper .geocoding-button");
    if (button) {
        // Keep long search feedback on a separate row without squeezing the input.
        const status = document.getElementById("geocoding-status");
        if (status) {
            status.setAttribute("role", "status");
            button.parentElement.after(status);
        }
        button.removeAttribute("style");
        button.textContent = "座標を取得";
    }
});
