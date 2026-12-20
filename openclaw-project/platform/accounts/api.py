"""UI-facing contract helpers: CSRF for script clients and one bootstrap call.

A replacement front end needs exactly two things before it can draw anything: a CSRF token (no HTML scraping) and the
signed-in user's feature map. Everything else is the documented /v1 resource API (see UI_CONTRACT.md).
"""
from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.middleware.csrf import get_token

from agentai_platform import chat as chat_rules
from . import wiring
from .views import endpoint, customer

API_VERSION = '2026-10-13'


@endpoint(['GET'])
def csrf(request):
    """Public. Returns a token to send as X-CSRFToken on every POST; also sets the CSRF cookie."""
    return JsonResponse({'csrf_token': get_token(request), 'api_version': API_VERSION})


def features(request):
    from .notifications import available
    return {
        'chat': True,
        'boards': wiring.boards_on(getattr(request, 'account_id', None)),
        'notifications': available(getattr(request, 'account_id', None)),
        'execution': wiring.switch_on('customer_execution'),      # false: messages are saved and wait; true: the assistant answers
        'browse': wiring.switch_on('browse_tasks'),               # the browser agent may be chosen for interactive goals
        'files': wiring.storage_ready(),
        'uploads': wiring.uploads_on(),
        'convert': wiring.convert_on(),                           # files can be turned into PDF, Word, Excel...: the Download-as buttons exist
        'telegram': bool(settings.TELEGRAM_ENABLED),
        'connectors': wiring.switch_on('connectors_linking'),
        'mcp': wiring.mcp_on(getattr(request, 'account_id', None)),           # remote MCP connections (the owner's mcp-connections.json); off until turned on
        'connected_services': wiring.connectors_on(getattr(request, 'account_id', None)),      # services built on the connector contract can be connected and read (roadmap Phase 3)
        'connector_writes': wiring.writes_on(getattr(request, 'account_id', None)),            # the assistant may prepare changes in them, each for the customer's approval
        'dashboard': wiring.hub_on(getattr(request, 'account_id', None)),                        # the Mail and Calendar pages (roadmap #D3, #D4)
        'knowledge': wiring.knowledge_on(getattr(request, 'account_id', None)),                  # the Sources page and the assistant's document tools (roadmap Phase 4)
        'commitments': wiring.knowledge_on(getattr(request, 'account_id', None)) or wiring.hub_on(getattr(request, 'account_id', None)),   # decisions and commitments (#43)
        'self_service': wiring.switch_on('account_self_service'),                              # export my data, delete a chat, close my account
        'role': getattr(request, 'org_role', None),                                             # the person's role in their organization (owner | admin | member | viewer)
        'billing_mode': wiring.access_mode(),             # invite_only | open | paid_required
        'requests': True,
        'usage': True,
    }


@endpoint(['GET'])
def presence(request):
    """Whether the assistant's workspace is asleep, waking or awake. Read-only; drives the chat scene.

    `waking` is a stopped workspace with a request waiting for it: the lifecycle worker is about to start it.
    """
    denied = customer(request)
    if denied:
        return denied
    with connection.cursor() as c:
        c.execute('SELECT observed_state FROM lifecycle_cells WHERE account_id=%s', [request.account_id])
        row = c.fetchone()
        c.execute("SELECT 1 FROM customer_requests WHERE account_id=%s AND state='waiting' AND paused=0 LIMIT 1", [request.account_id])
        queued = c.fetchone() is not None
    observed = row[0] if row else 'absent'
    if observed == 'running':
        state = 'awake'
    elif observed == 'stopped':
        state = 'waking' if queued else 'asleep'
    else:
        state = 'unknown'
    return JsonResponse({'state': state})


@endpoint(['GET'])
def app(request):
    """Signed-in bootstrap: who, what is available, where the account stands. One round trip for any shell."""
    denied = customer(request)
    if denied:
        return denied
    with connection.cursor() as c:
        c.execute('SELECT state FROM deployments WHERE account_id=%s ORDER BY generation DESC LIMIT 1', [request.account_id])
        row = c.fetchone()
    return JsonResponse({
        'api_version': API_VERSION,
        'user': {'email': request.user.email, 'role': 'customer'},
        'assistant': {'state': row[0] if row else 'not_provisioned'},
        'features': features(request),
        'limits': {'max_message_chars': chat_rules.MAX_MESSAGE_CHARS, 'max_projects': chat_rules.MAX_PROJECTS, 'max_conversations_per_project': chat_rules.MAX_CONVERSATIONS_PER_PROJECT},
        'links': {'classic_ui': '/account/', 'sign_out': '/auth/logout'},
    })
