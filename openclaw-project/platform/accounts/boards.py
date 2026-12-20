"""Protected board linking and on-demand project summaries."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.http import JsonResponse, HttpResponse
from django.db import transaction
from agentai_platform.board_status import BoardStatus
from agentai_platform.boards import PROVIDERS, valid_board
from agentai_platform.connector_kit import ConnectorFault
from agentai_platform import organizations
from agentai_platform.render.client import RenderRefused
from agentai_platform.adapters import CapabilityUnavailable
from . import wiring
from .access import guarded
from .services import rate
from .views import customer, endpoint


@endpoint(['POST'], ['provider','board','token','zone'], field_limits={'token':4096})
def link(request):
    denied = customer(request)
    if denied:
        return denied
    p = wiring.principal(request)
    if not wiring.boards_on(p.account_id):
        return JsonResponse({'error':'feature_off'}, status=404)
    rate('board.link', p.account_id, 10, 600)
    provider, board, token, zone = (request.input.get(k, '') for k in ('provider','board','token','zone'))
    if not valid_board(provider, board) or not token or not token.isascii() or not token.isprintable():
        raise ValueError('board')
    try:
        ZoneInfo(zone)
    except ZoneInfoNotFoundError:
        raise ValueError('zone') from None
    def connect():
        service = wiring.connector_service()
        with service.store.connect() as con:
            if not organizations.connector_allowed(con, p.account_id, provider):
                raise ConnectorFault('refused')
        credential = dict(access_token=token, board=board, zone=zone)
        adapter = service.registry.adapter(provider)
        wiring.connector_client(connectors=service).call(p.account_id, service.registry.declaration(provider),
            lambda: adapter.list(credential, ('board', board), None, 1))
        with transaction.atomic():
            cid = service.connect_declared(p, provider, board, tokens=credential)
            service.set_grants(p, cid, [dict(kind='board', id=board, name=board, access='read')])
        return JsonResponse({'connection':cid}, status=201)
    return guarded(connect)


@endpoint(['POST'], ['connection','board','operation','name','target','members'], structured=True)
def status(request):
    denied = customer(request)
    if denied:
        return denied
    p = wiring.principal(request)
    if not wiring.boards_on(p.account_id):
        return JsonResponse({'error':'feature_off'}, status=404)
    rate('board.status', p.account_id, 60, 600)
    args = request.input
    connection, board, op = (args.get(k, '') for k in ('connection','board','operation'))
    if not all(isinstance(v, str) and v for v in (connection,board,op)) or op not in ('refresh','report','document','milestone'):
        raise ValueError('operation')
    def run():
        service = BoardStatus(wiring.store(), wiring.connector_client())
        if op == 'milestone':
            if not all(isinstance(args.get(k), str) for k in ('name','target')):
                raise ValueError('target')
            service.milestone(p, connection, board, args['name'], args['target'], args.get('members'))
            return JsonResponse({'ok':True})
        result = service.refresh(p, connection, board, report=op == 'report')
        if op == 'document' and result['complete']:
            renderer = wiring.renderer()
            if renderer:
                try:
                    out = renderer.convert('report.txt', 'docx', {'report.txt':result['message'].encode()}, preview=False)
                    return HttpResponse(out['data'], content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                                        headers={'Content-Disposition':'attachment; filename="report.docx"'})
                except (RenderRefused, CapabilityUnavailable):
                    return JsonResponse({'error':'render_unavailable'}, status=503)
            return JsonResponse({'error':'render_unavailable'}, status=503)
        return JsonResponse(result)
    return guarded(run)


def refresh_due(now):
    """Run after the bounded delivery pass. Limit one board per pass and recheck the grant before emitting reminders."""
    if not wiring.switch_on('customer_boards'):
        return
    from agentai_platform.notifications import Notifications
    from agentai_platform.security import Principal, NotFound
    from .notifications import available
    from agentai_platform.permissions import NotPermitted
    store = wiring.store()
    with store.connect() as con:
        rows = con.execute("""SELECT g.account_id,g.granted_by,g.connection_id,g.resource_id
            FROM connector_grants g JOIN connector_connections c ON c.account_id=g.account_id AND c.id=g.connection_id
            LEFT JOIN connector_freshness f ON f.account_id=g.account_id AND f.connection_id=g.connection_id AND f.resource_kind=g.resource_kind AND f.resource_id=g.resource_id
            WHERE c.state='connected' AND g.resource_kind='board' AND g.resource_id!='*'
              AND coalesce(f.last_read_epoch,0)<=? ORDER BY coalesce(f.last_read_epoch,0) LIMIT 100""", (now-300,)).fetchall()
    for account, actor, connection, board in rows:
        if not wiring.boards_on(account):
            continue
        p = Principal(account, actor, 'customer')
        try:
            result = BoardStatus(store, wiring.connector_client()).refresh(p, connection, board)
            if not result['complete'] or not available(account):
                return
            service = Notifications(store)
            for item in result['tasks']:
                d = item['data']['due_epoch']
                if d and item['state'] != 'done' and -86400 <= d-now <= 86400:
                    phase = 'due' if now >= d else 'soon'
                    key = f"{connection}:{item['id']}:{d}:{phase}"
                    service.enqueue(p, 'deadline', key, 'A board task is due.' if phase == 'due' else 'A board task is due within a day.')
            return
        except (ConnectorFault, NotFound, NotPermitted):
            continue
