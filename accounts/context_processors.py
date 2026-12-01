"""Признаки роли и доступных разделов для общей навигации."""


def navigation_context(request):
    user = request.user
    is_manager = user.is_authenticated and user.has_perm("planner.change_plan")
    return {
        "is_manager": is_manager,
        "can_manage_plans": is_manager and user.is_staff,
    }
