from django.contrib import admin
from django.http import HttpRequest, HttpResponse
from django.urls import path
from ninja import NinjaAPI
from ninja.errors import ValidationError

from adapters.api.finance.views import router as finance_router
from adapters.api.health import health
from adapters.api.notifications.views import router as notifications_router
from adapters.api.users.views import router as users_router
from infrastructure.django_app import views as v

api = NinjaAPI(
    title="Life Admin Orchestrator API",
    version="1.0.0",
    description="Personal ERP powered by AI agents.",
)

api.add_router("/auth", users_router)
api.add_router("/finance", finance_router)
api.add_router("/notifications", notifications_router)

# CP2 — stable /api/v1/ contract for the mobile client (same routers, separate NinjaAPI)
api_v1 = NinjaAPI(
    title="Life Admin Orchestrator API v1",
    version="1.0.0",
    description="Personal ERP powered by AI agents — stable mobile contract.",
    urls_namespace="api-v1",
)

api_v1.add_router("/auth", users_router)
api_v1.add_router("/finance", finance_router)
api_v1.add_router("/notifications", notifications_router)


def spanish_validation_error(
    request: HttpRequest, exc: ValidationError | type[ValidationError]
) -> HttpResponse:
    # Do not expose English Pydantic internals or sensitive input values in the UI.
    return api.create_response(
        request,
        {"detail": "Revisa los datos del formulario: hay campos incompletos o inválidos."},
        status=422,
    )


api.add_exception_handler(ValidationError, spanish_validation_error)
api_v1.add_exception_handler(ValidationError, spanish_validation_error)

urlpatterns = [
    path("health/", health, name="health"),
    path("", v.landing, name="landing"),
    path("register/", v.register_page, name="register"),
    path("login/", v.login_page, name="login"),
    path("dashboard/", v.dashboard, name="dashboard"),
    path("finance/accounts/", v.finance_accounts_page, name="finance_accounts"),
    path("finance/income/", v.finance_income_page, name="finance_income"),
    path("finance/exchange/", v.finance_exchange_page, name="finance_exchange"),
    path("finance/expenses/", v.finance_expenses_page, name="finance_expenses"),
    path("finance/transactions/", v.finance_transactions_page, name="finance_transactions"),
    path("finance/savings/", v.finance_savings_page, name="finance_savings"),
    path("finance/planning/", v.finance_planning_page, name="finance_planning"),
    path("profile/", v.profile_page, name="profile"),
    path("finance/reports/", v.finance_reports_page, name="finance_reports"),
    path("finance/cashflow/", v.finance_cashflow_page, name="finance_cashflow"),
    path("finance/invoices/", v.finance_invoices_page, name="finance_invoices"),
    path("finance/recurring/", v.finance_recurring_page, name="finance_recurring"),
    path("finance/exchange-rates/", v.finance_exchange_rates_page, name="finance_exchange_rates"),
    path("admin/", admin.site.urls),
    path("api/", api.urls),  # web templates (session auth)
    path("api/v1/", api_v1.urls),  # mobile client (bearer token auth)
]
