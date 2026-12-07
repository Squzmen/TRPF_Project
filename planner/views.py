"""Страницы планов посетителей.

ПР9: список записей, карточка и статистика получают данные через
Django ORM; в списке добавлены фильтрация, сортировка и пагинация.
ПР10: статусы Plan.Status и методы менеджера Plan.objects.
ПР11: фильтры через PlanFilterForm; создание, редактирование (ModelForm
PlanForm) и отмена записи POST-запросом.
ПР13: список, карточка и формы записей используют классовые представления.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import (
    Avg,
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    Max,
    Min,
    Q,
    Sum,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from catalog.models import Event
from leisure.mixins import DataMixin
from planner.forms import OwnedPlanForm, PlanFilterForm
from planner.models import Plan
from visitors.models import User

PLANS_PER_PAGE = DataMixin.paginate_by
POPULAR_MIN_PLANS = 2

# Разрешённые значения параметра sort и поля сортировки.
PLAN_SORT_FIELDS = {
    "date": "event__event_date",
    "event": "event__name",
}


class PlanListView(LoginRequiredMixin, DataMixin, ListView):
    """Планы с фильтрами и устойчивым порядком для пагинации."""

    model = Plan
    template_name = "planner/plan_list.html"
    context_object_name = "plans"
    title_page = "Планы"
    paginate_by = PLANS_PER_PAGE
    ordering = (PLAN_SORT_FIELDS["date"], "id")
    allow_empty = True

    def get_queryset(self):
        self.filter_form = PlanFilterForm(self.request.GET)
        self.filter_form.is_valid()
        data = self.filter_form.cleaned_data

        plans = super().get_queryset().owned_by(self.request.user)
        if data.get("status"):
            plans = plans.filter(status=data["status"])
        if data.get("date"):
            plans = plans.for_date(data["date"])
        if data.get("event"):
            plans = plans.filter(event=data["event"])
        if data.get("sort"):
            plans = plans.order_by(PLAN_SORT_FIELDS[data["sort"]], "id")

        return plans.annotate(
            event_name=F("event__name"),
            event_date=F("event__event_date"),
            category=F("event__category"),
            user_name=F("user__name"),
        ).values(
            "id", "status", "event_id", "event_name", "event_date",
            "category", "user_id", "user_name", "owner_id",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        data = self.filter_form.cleaned_data
        context.update(
            form=self.filter_form,
            total=context["paginator"].count,
            active_total=self.object_list.active().count(),
            only_active=data.get("status") == Plan.Status.ACTIVE,
            sort=data.get("sort") or "date",
        )
        return context


def statistics(request):
    """Страница /plans/statistics/: aggregate() и annotate()."""
    active = Q(plans__status=Plan.Status.ACTIVE)

    # Количество записей по статусам: Count() с условием Q().
    by_status = Plan.objects.aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(status=Plan.Status.ACTIVE)),
        cancelled=Count("id", filter=Q(status=Plan.Status.CANCELLED)),
        completed=Count("id", filter=Q(status=Plan.Status.COMPLETED)),
    )

    totals = Plan.objects.active().aggregate(
        active_plans=Count("id"),
        total_price=Sum("event__ticket_price", default=0),
        avg_price=Avg("event__ticket_price", default=0),
        min_price=Min("event__ticket_price", default=0),
        max_price=Max("event__ticket_price", default=0),
    )

    # Запрос строится от Event, поэтому мероприятия без записей
    # остаются в результате со значением 0 (аналог LEFT JOIN).
    by_event = (
        Event.objects
        .annotate(active_plans=Count("plans", filter=active))
        .annotate(
            event_name=F("name"),
            seats_left=F("capacity") - F("active_plans"),
            revenue=ExpressionWrapper(
                F("active_plans") * F("ticket_price"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        )
        .values(
            "id",
            "event_name",
            "category",
            "capacity",
            "active_plans",
            "seats_left",
            "revenue",
        )
        .order_by("-active_plans", "name")
    )

    # Группировка по категории: values() + annotate().
    by_category = (
        Event.objects
        .values("category")
        .annotate(
            events_count=Count("id"),
            min_price=Min("ticket_price"),
            avg_price=Avg("ticket_price"),
            max_price=Max("ticket_price"),
            total_seats=Sum("capacity"),
        )
        .order_by("-events_count", "category")
    )

    # Условие на агрегат (аналог HAVING).
    popular = (
        Event.objects
        .annotate(active_plans=Count("plans", filter=active))
        .filter(active_plans__gte=POPULAR_MIN_PLANS)
        .annotate(event_name=F("name"))
        .values("event_name", "active_plans")
        .order_by("-active_plans", "name")
    )

    visitor_id = (
        request.user.visitor_id if request.user.is_authenticated else None
    )
    by_user = (
        User.objects.filter(pk=visitor_id)
        .annotate(
            user_name=F("name"),
            active_plans=Count("plans", filter=active),
            spent=Sum(
                "plans__event__ticket_price",
                filter=active,
                default=0,
            ),
        )
        .values("id", "user_name", "budget", "active_plans", "spent")
        .order_by("-spent", "name")
    )

    return render(
        request,
        "planner/statistics.html",
        {
            "totals": totals,
            "by_status": by_status,
            "by_event": by_event,
            "by_category": by_category,
            "popular": popular,
            "popular_min": POPULAR_MIN_PLANS,
            "by_user": by_user,
        },
    )


class OwnedPlanMixin(LoginRequiredMixin):
    """Запрашивает объекты только в пределах личного раздела."""

    def get_queryset(self):
        return super().get_queryset().owned_by(self.request.user)


class PlanDetailView(OwnedPlanMixin, DataMixin, DetailView):
    """Карточка записи; неизвестный идентификатор возвращает 404."""

    model = Plan
    queryset = Plan.objects.with_details()
    template_name = "planner/plan_detail.html"
    context_object_name = "plan"
    pk_url_kwarg = "plan_id"

    def get_context_data(self, **kwargs):
        return super().get_context_data(title=f"Запись №{self.object.pk}",
                                        **kwargs)


class PlanCreateView(LoginRequiredMixin, DataMixin, CreateView):
    """Создание записи с проверками PlanForm."""

    model = Plan
    form_class = OwnedPlanForm
    template_name = "planner/plan_form.html"
    title_page = "Новая запись на мероприятие"

    def get_initial(self):
        return {
            **super().get_initial(),
            "event": self.request.GET.get("event"),
        }

    def get_form_kwargs(self):
        visitor = self.request.user.visitor
        if visitor is None:
            raise PermissionDenied("К аккаунту нужно привязать посетителя.")
        return {**super().get_form_kwargs(), "visitor": visitor}

    def get_success_url(self):
        return reverse("planner:detail", args=[self.object.pk])

    def form_valid(self, form):
        form.instance.owner = self.request.user
        form.instance.status = Plan.Status.ACTIVE
        response = super().form_valid(form)
        messages.success(self.request, f"Запись №{self.object.pk} оформлена.")
        return response


class PlanUpdateView(OwnedPlanMixin, DataMixin, UpdateView):
    """Изменение только активной записи."""

    model = Plan
    queryset = Plan.objects.active().select_related("user")
    form_class = OwnedPlanForm
    template_name = "planner/plan_form.html"
    context_object_name = "plan"
    pk_url_kwarg = "plan_id"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            title=f"Изменение записи №{self.object.pk}", **kwargs,
        )

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "visitor": self.object.user}

    def get_success_url(self):
        return reverse("planner:detail", args=[self.object.pk])

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Запись №{self.object.pk} изменена.")
        return response


@login_required
@require_POST
def plan_cancel(request, plan_id):
    """POST /plans/<id>/cancel/: отмена записи (GET – ответ 405)."""
    plan = get_object_or_404(
        Plan.objects.active().owned_by(request.user), pk=plan_id,
    )
    # Запись не удаляется: меняется статус на CANCELLED.
    plan.cancel()
    messages.success(request, f"Запись №{plan.pk} отменена.")
    return redirect("planner:list")
