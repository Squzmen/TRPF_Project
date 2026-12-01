"""Маршруты приложения planner (планы посетителей)."""

from django.urls import path

from . import views

app_name = "planner"

urlpatterns = [
    path("", views.PlanListView.as_view(), name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("create/", views.PlanCreateView.as_view(), name="create"),
    path("<int:plan_id>/", views.PlanDetailView.as_view(), name="detail"),
    path("<int:plan_id>/edit/", views.PlanUpdateView.as_view(),
         name="update"),
    path("<int:plan_id>/cancel/", views.plan_cancel, name="cancel"),
]
