from application.schemas import FeatureUsageResponse, MonthlyLimitRequest, UsageResponse
from domain.entities.ai_usage import MonthlyUsage
from service.monthly_budget import MonthlyBudget


class UsageController:
    def __init__(self, budget: MonthlyBudget) -> None:
        self._budget = budget

    async def current_month(self, ai_key: str) -> UsageResponse:
        return _to_response(await self._budget.show(ai_key))

    async def change_limit(self, request: MonthlyLimitRequest, ai_key: str) -> UsageResponse:
        return _to_response(await self._budget.change_limit(ai_key, request.limit_usd))


def _to_response(usage: MonthlyUsage) -> UsageResponse:
    summary = usage.summary
    return UsageResponse(
        since=summary.since,
        until=summary.until,
        calls=sum(item.calls for item in summary.features),
        cost_usd=summary.cost_usd,
        calls_without_cost=sum(item.calls_without_cost for item in summary.features),
        limit_usd=usage.limit_usd,
        remaining_usd=usage.remaining_usd,
        limit_reached=usage.limit_reached,
        features=[
            FeatureUsageResponse(
                feature=item.feature,
                calls=item.calls,
                cost_usd=item.cost_usd,
                calls_without_cost=item.calls_without_cost,
                quantities=item.quantities,
            )
            for item in summary.features
        ],
    )
