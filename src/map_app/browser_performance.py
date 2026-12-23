"""Anonymous timing reports from the map and video pages."""
import json
import logging
import time

from django.core.cache import cache
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)


def timing_report(body):
    try:
        data = json.loads(body)
    except (ValueError, UnicodeError):
        return None
    if not isinstance(data, dict) or data.get("page") not in ("map", "videos"):
        return None
    value = data.get("lcp_ms")
    if type(value) is not int or not 0 < value <= 120_000:
        return None
    report = {"event": "performance", "page": data["page"], "lcp_ms": value}
    if data.get("screen") in ("small", "large"):
        report["screen"] = data["screen"]
    if data["page"] == "videos" and data.get("view") in ("list", "detail"):
        report["view"] = data["view"]
    return report


@require_POST
@csrf_exempt
def browser_performance(request):
    if request.headers.get("Origin") != f"{request.scheme}://{request.get_host()}":
        return HttpResponse(status=403)
    body = request.read(257)
    if request.content_type != "application/json" or len(body) > 256:
        return HttpResponse(status=400)
    report = timing_report(body)
    if report is None:
        return HttpResponse(status=400)
    # A site-wide ceiling avoids storing identifiers or unbounded cache keys.
    key = f"map-lcp:{request.get_host()}:{int(time.time()) // 60}"
    try:
        if not cache.add(key, 1, timeout=120) and cache.incr(key) > 60:
            return HttpResponse(status=429)
    except (ValueError, OSError):
        return HttpResponse(status=503)
    logger.warning(json.dumps(report))
    return HttpResponse(status=204)
