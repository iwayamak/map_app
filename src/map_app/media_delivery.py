"""Stable local URLs during the shared object-storage migration."""
from django.apps import apps
from django.conf import settings
from django.core.files.storage import default_storage
from django.db.models import Q
from django.http import Http404, HttpResponseRedirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .domain import get_location_model, get_location_photo_model, get_site_settings_model, get_video_model


def allowed(name, user):
    if not name or any(part in {"", ".", ".."} for part in name.split("/")) or "\\" in name:
        return False
    if name.startswith("videos/"):
        video = get_video_model()
        refs = video.objects.filter(Q(video_file=name) | Q(thumbnail=name))
        if user.is_active and user.is_staff and user.has_perm("map_app.view_video"):
            return refs.exists()
        if name.startswith("videos/direct/"):
            return False
        eligible = Q(is_published=True, processing_status=video.PROCESSING_READY) & ~Q(video_file="")
        return refs.filter(eligible).exists() and not refs.exclude(eligible).exists()
    if name.startswith(("location_photos/", "photos/")):
        return (get_location_photo_model().objects.filter(
            Q(image=name) | Q(thumbnail_small=name) | Q(thumbnail_medium=name)
        ).exists() or get_location_model().objects.filter(image=name).exists())
    if name.startswith("site/"):
        return get_site_settings_model().objects.filter(Q(site_logo=name) | Q(favicon=name)).exists()
    if name.startswith("admin-interface/") and apps.is_installed("admin_interface"):
        return apps.get_model("admin_interface", "Theme").objects.filter(
            Q(logo=name) | Q(favicon=name), active=True
        ).exists()
    return False


@require_safe
@never_cache
def deliver(request, name):
    if not getattr(settings, "MAP_MEDIA_BRIDGE", False) or not allowed(name, request.user):
        raise Http404
    response = HttpResponseRedirect(default_storage.delivery_url(name, request.method))
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex"
    return response
