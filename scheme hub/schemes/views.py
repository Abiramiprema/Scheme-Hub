from __future__ import annotations

import json

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .eligibility import eligible_schemes
from .forms import ApplicantForm
from .scheme_registry import get_scheme, iter_schemes
from .chatbot import generate_reply


def landing(request: HttpRequest) -> HttpResponse:
    return render(request, "schemes/landing.html")


def checker(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = ApplicantForm(request.POST)
        if form.is_valid():
            data = dict(form.cleaned_data)
            data["family_income"] = str(data["family_income"])
            if data.get("land_holding_acres") is not None:
                data["land_holding_acres"] = str(data["land_holding_acres"])
            request.session["applicant"] = data
            return redirect(reverse("results"))
    else:
        form = ApplicantForm()

    return render(request, "schemes/checker.html", {"form": form})


def results(request: HttpRequest) -> HttpResponse:
    data = request.session.get("applicant")
    if not data:
        return redirect(reverse("checker"))

    form = ApplicantForm(data)
    if not form.is_valid():
        return redirect(reverse("checker"))
    applicant = form.to_applicant()

    schemes = list(iter_schemes())
    eligible, rejected = eligible_schemes(applicant, schemes)

    return render(
        request,
        "schemes/results.html",
        {
            "applicant": applicant,
            "eligible_schemes": eligible,
            "rejected_reasons": rejected,
        },
    )


def scheme_detail(request: HttpRequest, slug: str) -> HttpResponse:
    scheme = get_scheme(slug)
    if scheme is None:
        raise Http404("Scheme not found")
    return render(request, "schemes/detail.html", {"scheme": scheme})


def chat_page(request: HttpRequest) -> HttpResponse:
    history = request.session.get("chat_history", [])
    if not history:
        history = [
            {
                "role": "assistant",
                "content": (
                    "Hi! Ask me anything — general questions or help with the demo schemes in this app. "
                    "For exact eligibility matching, use the Eligibility Checker (Checker in the menu)."
                ),
            }
        ]
        request.session["chat_history"] = history
    return render(request, "schemes/chat.html", {"history": history})


@require_http_methods(["POST"])
def chat_api(request: HttpRequest) -> HttpResponse:
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        payload = {}

    message = (payload.get("message") or "").strip()
    if not message:
        return HttpResponse(
            json.dumps({"error": "Message is required."}),
            content_type="application/json",
            status=400,
        )

    prior = request.session.get("chat_history", [])
    reply = generate_reply(message, history=prior)
    history = prior + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply},
    ]

    request.session["chat_history"] = history[-30:]
    return HttpResponse(json.dumps({"reply": reply, "history": request.session["chat_history"]}), content_type="application/json")
