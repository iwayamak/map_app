from django.conf import settings

from map_app.domain import map_cache_key


def rendered_key(name):
    # Do not serve cached HTML or search JSON containing the previous storage URLs.
    if getattr(settings, "MAP_MEDIA_BRIDGE", False):
        name = "site-media:v1:" + name
    return map_cache_key(name)


MAP_PAGE_CACHE_KEY = rendered_key("map_page_html")
MAP_PAGE_STALE_CACHE_KEY = rendered_key("map_page_html_stale")
MAP_FILTERED_PAGE_CACHE_KEY_PREFIX = rendered_key("map_page_filtered")
MAP_SEARCH_API_CACHE_KEY_PREFIX = rendered_key("map_search_api")
MAP_FILTERED_CACHE_VERSION_KEY = map_cache_key("cache_version:filtered_page")
MAP_SEARCH_API_CACHE_VERSION_KEY = map_cache_key("cache_version:search_api")
MAP_PAGE_WARMUP_LOCK_KEY = rendered_key("map_page_warmup_lock")
MAP_PAGE_WARMUP_PENDING_KEY = rendered_key("map_page_warmup_pending")
MAP_PAGE_RENDER_LOCK_KEY = rendered_key("map_page_render_lock")
SITE_SETTINGS_CACHE_KEY = rendered_key("sitesettings:pk1")
SITE_SETTINGS_DOMAIN_TERMS_CACHE_KEY = rendered_key("sitesettings:terms:pk1")
VIDEO_PROCESSING_WAKE_KEY = map_cache_key("video_processing_wake")
