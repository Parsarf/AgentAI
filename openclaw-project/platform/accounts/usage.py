from django.http import JsonResponse
from agentai_platform.budget import BudgetDenied
from . import wiring
from .views import endpoint,customer

@endpoint(['GET'])
def usage(request):
    denied=customer(request)
    if denied:return denied
    try:
        result=wiring.ledger().summary(wiring.principal(request))
        # Running estimates need a metered route adapter, not the task reservation.
        result['estimated_microusd']=None
        return JsonResponse(result)
    except BudgetDenied:
        return JsonResponse({'error':'usage_not_configured','live_provider_accounting_verified':False},status=503)
