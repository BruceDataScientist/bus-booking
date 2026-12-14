"""Top-level URL routing; app routes are added as each stage is built."""
from django.contrib import admin
from django.urls import path

urlpatterns = [path("admin/", admin.site.urls)]
