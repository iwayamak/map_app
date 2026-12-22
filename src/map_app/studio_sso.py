"""Optional OIDC client shared by the two suu3.jp maps. Never provisions users."""
import json
import os
import time
from functools import lru_cache
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

import requests
from authlib.integrations.base_client import OAuthError
from authlib.integrations.django_client import OAuth
from authlib.common.errors import AuthlibBaseError
from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model, login, logout
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import path
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_variables
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import RedirectView
from joserfc.errors import JoseError


def configuration(site):
    mapping = json.loads(os.environ["STUDIO_BINDINGS"])
    if (site not in ("piano", "goshuin") or not isinstance(mapping, dict) or not mapping
            or any(str(UUID(k)) != k or type(v) is not int or v <= 0 for k, v in mapping.items())
            or len(set(mapping.values())) != len(mapping)):
        raise ImproperlyConfigured("Each subject must map to one distinct local user")
    secret = os.environ["STUDIO_CLIENT_SECRET"]
    if len(secret) < 40:
        raise ImproperlyConfigured("Missing studio client credential")
    return {"site": site, "secret": secret, "issuer": "https://suu3.jp/admin/sso",
            "origin": f"https://{site}.suu3.jp", "bindings": mapping}


@lru_cache(maxsize=1)
def client():
    config = settings.STUDIO_SSO
    issuer = config["issuer"]
    return OAuth().register(
        "studio", client_id=config["site"], client_secret=config["secret"],
        issuer=issuer, authorize_url=issuer + "/authorize/", access_token_url=issuer + "/token/",
        jwks_uri=issuer + "/jwks/", id_token_signing_alg_values_supported=["RS256"],
        client_kwargs={"scope": "openid", "code_challenge_method": "S256", "default_timeout": 5},
    )


@never_cache
@require_GET
def start(request):
    target = request.GET.get("next", "/admin/")
    if not (url_has_allowed_host_and_scheme(target, allowed_hosts=set(), require_https=True)
            and urlsplit(target).path.startswith("/admin/")):
        target = "/admin/"
    if request.user.is_staff:
        return HttpResponseRedirect(target)
    response = client().authorize_redirect(request, settings.STUDIO_SSO["origin"] + "/admin/sso/callback/")
    # Bind the destination to the corresponding Authlib flow, even across tabs.
    state = parse_qs(urlsplit(response["Location"]).query)["state"][0]
    now = time.time()
    pending = {k: v for k, v in request.session.get("studio_targets", {}).items() if v[1] > now}
    request.session["studio_targets"] = dict(list(pending.items())[-4:] + [(state, [target, now + 600])])
    response["Referrer-Policy"] = "no-referrer"
    return response


def allowed_user(claims):
    config = settings.STUDIO_SSO
    if (claims.get("iss") != config["issuer"] or not claims.get("generation")
            or claims.get("amr") not in (["otp"], ["suu3:trusted-browser"])):
        return None
    pk = config["bindings"].get(claims.get("sub"))
    if pk:
        return get_user_model().objects.filter(pk=pk, is_staff=True, is_active=True).first()


@sensitive_variables()
def check_portal(ticket, action="check"):
    result = requests.post(settings.STUDIO_SSO["issuer"] + "/status/", timeout=4,
                           headers={"Authorization": "Bearer " + ticket["token"]},
                           data={"action": action}, allow_redirects=False)
    result.raise_for_status()
    data = result.json()
    if action == "logout":
        return data.get("active") is False
    return (data.get("active") is True and data.get("client") == settings.STUDIO_SSO["site"]
            and data.get("sub") == ticket["sub"] and data.get("generation") == ticket["generation"])


@never_cache
@require_GET
@sensitive_variables()
def callback(request):
    pending = request.session.get("studio_targets", {})
    target, expires = pending.pop(request.GET.get("state"), (None, 0))
    request.session["studio_targets"] = pending
    if not target or time.time() >= expires or request.user.is_authenticated:
        return HttpResponse('確認の有効時間が切れました。<a href="/admin/">管理画面に戻る</a>', status=400)
    try:
        tokens = client().authorize_access_token(request, leeway=10)
        claims = tokens["userinfo"]
        user = allowed_user(claims)
        if user:
            ticket = {"sub": claims["sub"], "generation": claims["generation"], "token": tokens["access_token"]}
            if check_portal(ticket):
                login(request, user)
                request.session["studio_ticket"] = ticket
                return HttpResponseRedirect(target)
    except (AuthlibBaseError, OAuthError, JoseError, KeyError, ValueError, requests.RequestException):
        return HttpResponse('認証を確認できませんでした。<a href="/admin/">ログインをやり直す</a>', status=400)
    return HttpResponse("このマップに紐づいた有効な管理者がいません。", status=403)


@never_cache
@require_POST
def sign_out(request):
    ticket = request.session.get("studio_ticket")
    logout(request)
    if ticket:
        try:
            if not check_portal(ticket, "logout"):
                raise ValueError()
        except (requests.RequestException, ValueError):
            return HttpResponse("このサイトからログアウトしました。ポータルでもログアウトしてください。", status=503)
    return HttpResponseRedirect("/")


class VerifiedSession:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if SESSION_KEY in request.session:
            ticket = request.session.get("studio_ticket")
            valid = (ticket and request.user.is_staff and request.user.is_active
                     and request.user.pk == settings.STUDIO_SSO["bindings"].get(ticket["sub"]))
            if valid:
                try:
                    valid = check_portal(ticket)
                except (requests.RequestException, ValueError):
                    if request.path_info.startswith("/admin/") and request.path_info != "/admin/logout/":
                        return HttpResponse("共通ログインの応答がありません。しばらく待ってください。", status=503)
                    valid = request.path_info == "/admin/logout/"
            if not valid:
                logout(request)
        response = self.get_response(request)
        if request.path_info.startswith("/admin/sso/"):
            response["Referrer-Policy"] = "no-referrer"
        return response


routes = [
    path("admin/login/", start),
    path("admin/sso/callback/", callback),
    path("admin/logout/", sign_out),
    path("admin/password_change/", RedirectView.as_view(url="https://suu3.jp/admin/password_change/")),
]
