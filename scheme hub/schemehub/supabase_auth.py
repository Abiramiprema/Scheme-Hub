from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from typing import Any

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.http import HttpRequest, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST


def _supabase_ready() -> bool:
    return bool(
        settings.SUPABASE_URL
        and settings.SUPABASE_ANON_KEY
    )


def _safe_next(request: HttpRequest, raw: str) -> str:
    default = reverse("checker")
    if not raw:
        return default
    if url_has_allowed_host_and_scheme(
        raw,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return raw
    return default


@ensure_csrf_cookie
def supabase_login(request: HttpRequest):
    configured = _supabase_ready()
    supabase_config: dict[str, Any] = {
        "url": settings.SUPABASE_URL,
        "anon_key": settings.SUPABASE_ANON_KEY,
        "sync_url": request.build_absolute_uri(reverse("supabase_session_sync")),
        "next": request.GET.get("next") or reverse("checker"),
        "configured": configured,
    }
    return render(
        request,
        "registration/login.html",
        {"supabase_config": supabase_config},
    )


@ensure_csrf_cookie
def supabase_signup(request: HttpRequest):
    configured = _supabase_ready()
    supabase_config: dict[str, Any] = {
        "url": settings.SUPABASE_URL,
        "anon_key": settings.SUPABASE_ANON_KEY,
        "sync_url": request.build_absolute_uri(reverse("supabase_session_sync")),
        "next": request.GET.get("next") or reverse("checker"),
        "configured": configured,
    }
    return render(
        request,
        "registration/signup.html",
        {"supabase_config": supabase_config},
    )


@ensure_csrf_cookie
def supabase_forgot_password(request: HttpRequest):
    configured = _supabase_ready()
    supabase_config: dict[str, Any] = {
        "url": settings.SUPABASE_URL,
        "anon_key": settings.SUPABASE_ANON_KEY,
        "reset_redirect": request.build_absolute_uri(reverse("reset_password")),
        "configured": configured,
    }
    return render(
        request,
        "registration/forgot_password.html",
        {"supabase_config": supabase_config},
    )


@ensure_csrf_cookie
def supabase_reset_password(request: HttpRequest):
    """
    Supabase recovery redirect target.
    The recovery access token is delivered in the URL hash, so the template
    uses JS to read it and call supabase.auth.updateUser({password}).
    """
    configured = _supabase_ready()
    supabase_config: dict[str, Any] = {
        "url": settings.SUPABASE_URL,
        "anon_key": settings.SUPABASE_ANON_KEY,
        "configured": configured,
    }
    return render(
        request,
        "registration/reset_password.html",
        {"supabase_config": supabase_config},
    )


@require_POST
def supabase_session_sync(request: HttpRequest):
    if not _supabase_ready():
        return JsonResponse({"error": "Supabase is not configured on the server."}, status=503)

    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    token = (body.get("access_token") or "").strip()
    if not token:
        return JsonResponse({"error": "Missing access_token."}, status=400)

    payload: dict[str, Any] | None = None
    jwt_secret = (getattr(settings, "SUPABASE_JWT_SECRET", "") or "").strip()

    # 1) Legacy/local JWT verification (works for HS256 projects).
    if jwt_secret:
        try:
            payload = jwt.decode(
                token,
                jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
        except jwt.PyJWTError:
            payload = None

    # 2) Supabase Auth API verification (works across modern key/token setups).
    if payload is None:
        base = settings.SUPABASE_URL.rstrip("/")
        user_url = f"{base}/auth/v1/user"
        req = Request(
            user_url,
            headers={
                "Authorization": f"Bearer {token}",
                "apikey": settings.SUPABASE_ANON_KEY,
            },
            method="GET",
        )
        try:
            with urlopen(req, timeout=8) as resp:
                raw = resp.read().decode("utf-8")
            user_info = json.loads(raw or "{}")
            user_id = (user_info.get("id") or "").strip()
            if not user_id:
                return JsonResponse({"error": "Invalid or expired session."}, status=401)
            payload = {
                "sub": user_id,
                "email": (user_info.get("email") or "").strip(),
                # Use expected issuer for consistency with the rest of this flow.
                "iss": f"{base}/auth/v1",
            }
        except (HTTPError, URLError, TimeoutError, ValueError):
            return JsonResponse({"error": "Invalid or expired session."}, status=401)

    iss = payload.get("iss") or ""
    base = settings.SUPABASE_URL.rstrip("/")
    expected_iss = f"{base}/auth/v1"
    if iss != expected_iss:
        return JsonResponse({"error": "Invalid token issuer."}, status=401)

    sub = (payload.get("sub") or "").strip()
    if not sub:
        return JsonResponse({"error": "Invalid token subject."}, status=401)

    email = (payload.get("email") or "").strip()

    User = get_user_model()
    user, created = User.objects.get_or_create(
        username=sub,
        defaults={"email": email or "", "is_active": True},
    )
    if created:
        user.set_unusable_password()
    if email and user.email != email:
        user.email = email
    user.save()

    login(request, user, backend="django.contrib.auth.backends.ModelBackend")

    redirect_to = _safe_next(request, (body.get("next") or "").strip())
    return JsonResponse({"ok": True, "redirect": redirect_to})
