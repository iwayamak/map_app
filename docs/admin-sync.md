# 管理画面の共通部品を更新する

同じ親ディレクトリに `suusan_portal` と `map_app` を置き、`map_app` で実行する。

1. 共通のスタイル・操作・サイト切替は `suusan_portal/portal` 側で編集する。
   ポータルだけの CSS は既存の `/* portal-only:start */` と `/* portal-only:end */` で囲む。
   対象は admin_account.css、admin_typography.css、switcher.css のみ。入れ子は不可。
2. マップ固有の変更は `src/map_app/static/map_app/studio/` の map_admin.css、
   map_list.js、surfaces.css、surfaces.js などに置く。生成ファイルは直接編集しない。
3. `python3 scripts/sync_portal_admin.py --check` で差分を確認する。
   変更があると対象ファイルを表示し、終了コード 1 を返す。ファイルは変更しない。
4. `python3 scripts/sync_portal_admin.py` で更新し、差分と両マップの管理画面を確認する。
   再度 `--check` が成功することを確認し、生成されたファイルも変更に含める。

実行時はマップに同梱したファイルを参照する。ポータルとの通信や同期処理は発生しない。
