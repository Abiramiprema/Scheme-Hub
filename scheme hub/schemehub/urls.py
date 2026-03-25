"""
URL configuration for schemehub project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from . import supabase_auth

urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        'accounts/login/',
        supabase_auth.supabase_login,
        name='login',
    ),
    path(
        'accounts/signup/',
        supabase_auth.supabase_signup,
        name='signup',
    ),
    path(
        'accounts/forgot/',
        supabase_auth.supabase_forgot_password,
        name='forgot_password',
    ),
    path(
        'accounts/reset/',
        supabase_auth.supabase_reset_password,
        name='reset_password',
    ),
    path(
        'accounts/auth/supabase/',
        supabase_auth.supabase_session_sync,
        name='supabase_session_sync',
    ),
    path(
        'accounts/logout/',
        auth_views.LogoutView.as_view(),
        name='logout',
    ),
    path('', include('schemes.urls')),
]
