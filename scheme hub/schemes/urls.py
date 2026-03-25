from django.urls import path

from . import views


urlpatterns = [
    path("", views.landing, name="landing"),
    path("checker/", views.checker, name="checker"),
    path("results/", views.results, name="results"),
    path("scheme/<slug:slug>/", views.scheme_detail, name="scheme_detail"),
    path("chat/", views.chat_page, name="chat_page"),
    path("api/chat/", views.chat_api, name="chat_api"),
]

