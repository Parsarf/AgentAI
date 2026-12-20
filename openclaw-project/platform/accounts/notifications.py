"""Notification settings, inbox and bounded delivery via the existing mail timer."""
import time

from django.conf import settings
from django.core.mail import send_mail
from django.http import JsonResponse
from agentai_platform.notifications import Notifications, SUBJECTS
from agentai_platform.rollout import enabled
from agentai_platform.security import NotFound, Principal
from . import wiring
from .delivery import deliverable
from .models import Identity
from .services import rate
from .views import customer, endpoint


def available(account):
    return wiring.switch_on('customer_notifications') and enabled(settings.NOTIFICATIONS_FILE, 'customer_notifications', account)


@endpoint(['GET', 'POST'], ['kind', 'settings'], structured=True)
def inbox(request):
    denied = customer(request)
    if denied:
        return denied
    p = wiring.principal(request)
    if not available(p.account_id):
        return JsonResponse({'enabled': False}, status=404 if request.method == 'POST' else 200)
    service = Notifications(wiring.store())
    if request.method == 'POST':
        rate('notification.change', p.account_id, 60, 600)
        kind = request.input.get('kind')
        if not isinstance(kind, str) or kind not in SUBJECTS:
            raise ValueError('kind')
        service.configure(p, kind, request.input.get('settings'))
    return JsonResponse({'enabled': True, 'preferences': service.preferences(p), 'items': service.inbox(p)})


def email(p, kind, batch, items):
    identity = Identity.objects.select_related('user').filter(account_id=p.account_id, user_id=p.actor_id,
        role='customer', verified=True, user__is_active=True).first()
    if not identity or not deliverable(identity.user.email) or not available(p.account_id):
        return False
    origin = settings.PUBLIC_ORIGIN
    title = SUBJECTS[kind] if len(items) == 1 else f'{len(items)} updates from Lumina'
    body = '\n'.join(item['subject'] + ' ' + origin + item['link'] for item in items)
    body += f'\n\nUnsubscribe from these emails in Settings: {origin}/app/settings/notifications?kind={kind}'
    return send_mail(title, body, settings.DEFAULT_FROM_EMAIL, [identity.user.email]) == 1


def collect(store, service, now):
    """Only project actionable handoffs and recent failed scheduled runs. Idempotent after restart."""
    with store.connect() as con:
        events = con.execute("""
            SELECT h.account_id,h.actor_id,'approval',h.id,h.conversation_id,h.expires_epoch<=?
            FROM handoffs h WHERE h.state='waiting' AND h.kind IN ('action_approval','workflow_approval')
              AND h.expires_epoch>? AND NOT EXISTS (SELECT 1 FROM notification_outbox o WHERE
                o.account_id=h.account_id AND o.actor_id=h.actor_id AND o.kind='approval' AND o.event_key=h.id)
            UNION ALL
            SELECT q.account_id,q.actor_id,'failure',q.id,q.conversation_id,1 FROM schedule_runs r
            JOIN customer_requests q ON q.account_id=r.account_id AND q.id=r.request_id
            WHERE r.finished_epoch>=? AND r.state IN ('failed','blocked') AND NOT EXISTS
              (SELECT 1 FROM notification_outbox o WHERE o.account_id=q.account_id AND o.actor_id=q.actor_id
               AND o.kind='failure' AND o.event_key=q.id)
            LIMIT 200""", (now + 3600, now, now - 86400)).fetchall()
    for account, actor, kind, key, conversation, urgent in events:
        if available(account):
            try:
                service.enqueue(Principal(account, actor, 'customer'), kind, key,
                                conversation=conversation, urgent=bool(urgent))
            except NotFound:
                continue  # Source removed before enqueue.


def deliver_pending():
    if not wiring.switch_on('customer_notifications'):
        return
    store = wiring.store()
    service = Notifications(store)
    collect(store, service, int(time.time()))
    with store.connect() as con:
        groups = con.execute("""SELECT account_id,actor_id,kind,channel FROM notification_delivery
              JOIN notification_outbox USING(account_id,actor_id,id)
              WHERE state='pending' AND due_epoch<=? GROUP BY account_id,actor_id,kind,channel
              ORDER BY min(due_epoch) LIMIT 100""", (int(time.time()),)).fetchall()
    sent = 0
    for account, actor, kind, channel in groups:
        if not available(account) or channel == 'email' and sent >= 10:
            continue
        p = Principal(account, actor, 'customer')
        try:
            if channel == 'email':
                sent += 1
                service.dispatch(p, kind, channel, email)
            elif channel == 'in_app':
                service.dispatch(p, kind, channel, lambda *_: True)
        except NotFound:
            continue  # Removed member. No delivery, even if the job was queued before removal.
