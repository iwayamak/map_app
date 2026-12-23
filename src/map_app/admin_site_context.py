import re

from django.conf import settings
from django.contrib import admin


# Only the two participating deployments share navigation. Never build outbound
# links from request headers or user-controlled query strings.
STUDIO_HOSTS = {
    "piano.suu3.jp": "piano",
    "goshuin.suu3.jp": "goshuin",
}


STUDIO_CARDS = {
    "Location": ("Places", "所在地・写真・タグの管理"),
    "Tag": ("Tags", "場所の分類と表示順"),
    "ActivityLog": ("Records", "日付・場所・記録内容の管理"),
    "ActivityItem": ("Items", "記録で選択する項目の管理"),
    "Video": ("Videos", "アップロード・公開・おすすめ設定"),
    "SiteSettings": ("Settings", "サイト名・ロゴ・表示設定"),
    "DomainFieldDefinition": ("Fields", "場所や記録に追加する入力項目"),
    "User": ("Users", "アカウントと利用権限"),
    "Group": ("Groups", "グループごとの権限設定"),
    "Theme": ("Theme", "管理画面のテーマ設定"),
}


def prepare_studio_cards(app_list):
    """Decorate the permission-filtered apps without generating new destinations."""
    order = ("ActivityLog", "Location", "Video", "ActivityItem", "Tag", "DomainFieldDefinition", "SiteSettings")
    priority = {name: i for i, name in enumerate(order)}
    for app in app_list:
        if app["app_label"] == "map_app":
            app["models"].sort(key=lambda m: priority.get(m["object_name"], len(priority)))
        if app["app_label"] == "admin_interface":
            app["name"] = "表示設定"
        for model in app["models"]:
            key = model["object_name"]
            if key == "Theme":
                model["name"] = "テーマ"
            model["kicker"], model["description"] = STUDIO_CARDS.get(key, (key, ""))
    app_list.sort(key=lambda app: app["app_label"] != "map_app")


def studio_for_host(host):
    return STUDIO_HOSTS.get(host.partition(":")[0].lower())


def studio_account_links(site, sso):
    if site not in STUDIO_HOSTS.values() or not sso or sso["site"] != site:
        return {}
    source = "?from_site=" + site
    return {
        "studio_account_url": sso["issuer"] + "/" + source,
        "studio_password_url": sso["issuer"].removesuffix("/sso") + "/password_change/" + source,
    }


def hide_shared_admin_app_entries(app_list, app_label=None):
    app_list = [app for app in app_list if app.get("app_label") != "map_app"]
    if app_label == "map_app":
        return []
    return app_list


def admin_header_theme(terms):
    """Use the same public settings for the header and the solid control color."""
    def color(key, default):
        value = str(terms.get(key) or "").strip()
        return value if re.fullmatch(r"#[0-9a-fA-F]{6}", value) else default

    if str(terms.get("header_bg_mode")).strip() == "solid":
        base = color("header_bg_solid_color", "#667eea")
        return base, base

    try:
        angle = int(terms.get("header_bg_gradient_angle", 135))
    except (TypeError, ValueError, OverflowError):
        angle = 135
    start = color("header_bg_gradient_from", "#667eea")
    end = color("header_bg_gradient_to", "#764ba2")
    return start, f"linear-gradient({angle}deg, {start} 0%, {end} 100%)"


def build_admin_header_background(terms):
    return admin_header_theme(terms)[1]


def install_admin_site_context(
    *,
    site_settings_model,
    default_domain_terms_func,
    location_model,
    tag_model,
    activity_log_model,
    activity_item_model,
    video_model,
    site_settings_verbose_default="サイト設定",
    app_title_default="マップ",
):
    original_get_app_list = admin.site.get_app_list
    original_each_context = admin.site.each_context

    def _resolve_site_context():
        try:
            settings_obj = site_settings_model.load()
            if settings_obj:
                return settings_obj, settings_obj.get_domain_terms()
        except Exception:
            pass
        return None, default_domain_terms_func()

    def _apply_admin_labels(terms):
        app_title = (terms.get("app_title") or app_title_default).strip()
        admin.site.site_header = f"{app_title} 管理画面"
        admin.site.site_title = app_title

        location_model._meta.verbose_name = terms.get("admin_label_location", "場所")
        location_model._meta.verbose_name_plural = terms.get("admin_label_location", "場所")
        tag_model._meta.verbose_name = terms.get("admin_label_tag", "タグ")
        tag_model._meta.verbose_name_plural = terms.get("admin_label_tag", "タグ")
        activity_log_model._meta.verbose_name = terms.get("admin_label_activity_log", "記録")
        activity_log_model._meta.verbose_name_plural = terms.get("admin_label_activity_log", "記録")
        activity_item_model._meta.verbose_name = terms.get("admin_label_activity_item", "記録項目マスター")
        activity_item_model._meta.verbose_name_plural = terms.get("admin_label_activity_item", "記録項目マスター")
        video_model._meta.verbose_name = terms.get("admin_label_video", "動画")
        video_model._meta.verbose_name_plural = terms.get("admin_label_video", "動画")
        site_settings_model._meta.verbose_name = terms.get("admin_label_site_settings", site_settings_verbose_default)
        site_settings_model._meta.verbose_name_plural = terms.get("admin_label_site_settings", site_settings_verbose_default)

    def _patched_get_app_list(request, app_label=None):
        app_list = original_get_app_list(request, app_label=app_label)
        if getattr(settings, "MAP_APP_HIDE_SHARED_ADMIN_APP", False):
            app_list = hide_shared_admin_app_entries(app_list, app_label=app_label)
        terms = getattr(request, "_map_app_domain_terms", None)
        if terms is None:
            settings_obj, terms = _resolve_site_context()
            request._map_app_site_settings = settings_obj
            request._map_app_domain_terms = terms
        _apply_admin_labels(terms)

        model_label_map = {
            "Location": terms.get("admin_label_location", "場所"),
            "Tag": terms.get("admin_label_tag", "タグ"),
            "ActivityLog": terms.get("admin_label_activity_log", "記録"),
            "ActivityItem": terms.get("admin_label_activity_item", "記録項目マスター"),
            "Video": terms.get("admin_label_video", "動画"),
            "SiteSettings": terms.get("admin_label_site_settings", site_settings_verbose_default),
        }

        if studio_for_host(request.get_host()):
            prepare_studio_cards(app_list)

        for app in app_list:
            if app.get("app_label") not in {"map_app", "piano_map"}:
                continue
            for model in app.get("models", []):
                object_name = model.get("object_name")
                if object_name in model_label_map and model_label_map[object_name]:
                    model["name"] = model_label_map[object_name]
        return app_list

    def _patched_each_context(request):
        context = original_each_context(request)
        context["studio_site"] = studio_for_host(request.get_host())
        if context["studio_site"] and request.user.is_authenticated:
            from django.contrib.admin.models import LogEntry

            sso = getattr(settings, "STUDIO_SSO", None)
            if context["has_permission"]:
                context.update(studio_account_links(context["studio_site"], sso))

            # Filter before slicing so test actions never displace real activity.
            context["studio_recent"] = (
                LogEntry.objects.filter(user_id=request.user.pk)
                .exclude(content_type__app_label="map_app", content_type__model__in=("tag", "video"),
                         object_repr__in=("TEST", "test", "Test", "テスト"))
                .select_related("content_type")
                .order_by("-action_time", "-pk")[:10]
            )
        terms = getattr(request, "_map_app_domain_terms", None)
        if terms is None:
            settings_obj, terms = _resolve_site_context()
            request._map_app_domain_terms = terms
            request._map_app_site_settings = settings_obj
        else:
            settings_obj = getattr(request, "_map_app_site_settings", None)
        _apply_admin_labels(terms)
        # Django captures these values before it builds the first app list.
        context["site_title"] = admin.site.site_title
        context["site_header"] = admin.site.site_header
        try:
            if settings_obj is None:
                settings_obj = site_settings_model.load()
            context["admin_site_logo_url"] = settings_obj.site_logo.url if settings_obj and settings_obj.site_logo else ""
        except Exception:
            context["admin_site_logo_url"] = ""
        context["admin_loading_spinner_style"] = (terms.get("loading_spinner_style") or "simple_ring").strip()
        context["admin_header_logo_emoji"] = (terms.get("header_logo_emoji") or "🎹").strip()
        context["admin_header_subtitle"] = (terms.get("subtitle") or "").strip()
        context["admin_brand_color"], context["admin_header_background"] = admin_header_theme(terms)
        return context

    admin.site.get_app_list = _patched_get_app_list
    admin.site.each_context = _patched_each_context
