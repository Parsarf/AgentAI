"""Account and actor scoped reminders. Only a confirmed receipt completes a delivery."""
import re
import json
import time
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .lifecycle.coordinator import Coordinator
from .permissions import may
from .security import NotFound

SUBJECTS = {
    'approval': 'An approval needs you', 'failure': 'A run needs attention',
    'deadline': 'A deadline is approaching', 'watch': 'Something changed',
    'report': 'Your report is ready', 'brief': 'Your morning brief is ready',
    'followup': 'A follow-up is due', 'reminder': 'You have a reminder',
}
CHANNELS = ('in_app', 'email')


def defaults(kind):
    return dict(channels=['in_app'], zone='UTC', quiet=None,
                cadence='daily' if kind in ('report', 'watch') else 'immediate',
                urgent=kind in ('approval', 'failure'))


def validate(value):
    if not isinstance(value, dict) or value.keys() != defaults('reminder').keys():
        raise ValueError('preferences')
    channels = value['channels']
    if not isinstance(channels, list) or any(c not in CHANNELS for c in channels) or len(set(channels)) != len(channels):
        raise ValueError('channels')
    if type(value['urgent']) is not bool or value['cadence'] not in ('immediate', 'hourly', 'daily'):
        raise ValueError('cadence')
    if not isinstance(value['zone'], str):
        raise ValueError('zone')
    try:
        ZoneInfo(value['zone'])
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError('zone') from None
    quiet = value['quiet']
    if quiet is not None and not (isinstance(quiet, list) and len(quiet) == 2 and quiet[0] != quiet[1]
                                  and all(type(x) is int and 0 <= x < 1440 for x in quiet)):
        raise ValueError('quiet')


def due(settings, created, now, urgent):
    """Next hourly boundary or local 08:00. Walk real minutes through DST gaps and folds."""
    if urgent and settings['urgent']:
        return now
    zone = ZoneInfo(settings['zone'])
    local = datetime.fromtimestamp(created, zone)
    target = created
    if settings['cadence'] != 'immediate':
        wall = local.replace(tzinfo=None, minute=0, second=0, microsecond=0)
        if settings['cadence'] == 'hourly':
            wall += timedelta(hours=1)
        else:
            wall = wall.replace(hour=8) + timedelta(days=int(local.hour >= 8))
        # Resolve skipped local times at the first valid minute, and choose the first fold.
        target = int(wall.replace(tzinfo=zone).timestamp())
        if datetime.fromtimestamp(target, zone).replace(tzinfo=None) != wall:
            while datetime.fromtimestamp(target - 60, zone).replace(tzinfo=None) >= wall:
                target -= 60
    target = max(now, target)
    if settings['quiet']:
        start, end = settings['quiet']
        for _ in range(1561):
            local = datetime.fromtimestamp(target, zone)
            if (local.hour * 60 + local.minute - start) % 1440 >= (end - start) % 1440:
                return target
            target += 60 - local.second
        raise ValueError('invalid quiet interval')
    return target


def link(row):
    return '/app/chat/' + row['conversation_id'] if row['conversation_id'] else '/app/activity'


def accessible(con, p, conversation):
    return not conversation or (may(con, p.account_id, p.actor_id, 'conversation.read')
        and con.execute('SELECT 1 FROM conversations WHERE account_id=? AND id=?',
                        (p.account_id, conversation)).fetchone() is not None)


class Notifications:
    def __init__(self, store, *, clock=time.time):
        self.store, self.clock = store, clock
        self.coordinator = Coordinator(store, clock=clock)

    def _settings(self, con, p, kind):
        if kind not in SUBJECTS:
            raise ValueError('kind')
        row = con.execute('SELECT settings FROM notification_preferences WHERE account_id=? AND actor_id=? AND kind=?',
                          (p.account_id, p.actor_id, kind)).fetchone()
        return json.loads(row[0]) if row else defaults(kind)

    def preferences(self, p):
        with self.store.connect() as con:
            self.store._authorize(con, p)
            return {k: self._settings(con, p, k) for k in SUBJECTS}

    def configure(self, p, kind, settings):
        validate(settings)
        with self.coordinator.transaction() as con:
            self.store._authorize(con, p)
            self._settings(con, p, kind)
            con.execute('INSERT INTO notification_preferences VALUES (?,?,?,?) ON CONFLICT(account_id,actor_id,kind) DO UPDATE SET settings=excluded.settings',
                        (p.account_id, p.actor_id, kind, json.dumps(settings)))
            con.execute("""UPDATE notification_delivery SET due_epoch=0 WHERE account_id=? AND actor_id=?
                         AND state='pending' AND id IN (SELECT id FROM notification_outbox WHERE account_id=? AND actor_id=? AND kind=?)""",
                        (p.account_id, p.actor_id, p.account_id, p.actor_id, kind))

    def enqueue(self, p, kind, key, body='', *, conversation=None, urgent=False):
        if not isinstance(key, str) or not 1 <= len(key) <= 200 or not isinstance(body, str) or len(body) > 500:
            raise ValueError('notification')
        if conversation is not None and not re.fullmatch('[a-zA-Z0-9_-]{1,128}', conversation):
            raise ValueError('conversation')
        with self.coordinator.transaction() as con:
            self.store._authorize(con, p)
            settings = self._settings(con, p, kind)
            if not accessible(con, p, conversation):
                raise NotFound('unavailable')
            scope = (p.account_id, p.actor_id)
            existing = con.execute('SELECT id FROM notification_outbox WHERE account_id=? AND actor_id=? AND kind=? AND event_key=?',
                                   (*scope, kind, key)).fetchone()
            if existing:
                return existing[0]
            now, ident = int(self.clock()), uuid.uuid4().hex
            con.execute('INSERT INTO notification_outbox VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (*scope, ident, kind, key, conversation, SUBJECTS[kind], body, int(urgent), now))
            for channel in settings['channels']:
                con.execute("INSERT INTO notification_delivery(account_id,actor_id,id,channel,state,due_epoch) VALUES (?,?,?,?,'pending',?)",
                            (*scope, ident, channel, due(settings, now, now, urgent)))
            return ident

    def cancel(self, p, ident):
        with self.coordinator.transaction() as con:
            self.store._authorize(con, p)
            con.execute("UPDATE notification_delivery SET state='cancelled' WHERE account_id=? AND actor_id=? AND id=? AND state='pending'",
                        (p.account_id, p.actor_id, ident))

    def inbox(self, p):
        with self.store.connect() as con:
            self.store._authorize(con, p)
            rows = con.execute("""SELECT o.*, d.batch FROM notification_outbox o JOIN notification_delivery d USING(account_id,actor_id,id)
                WHERE account_id=? AND actor_id=? AND channel='in_app' AND state='delivered' ORDER BY created_epoch DESC,o.id LIMIT 100""",
                               (p.account_id, p.actor_id)).fetchall()
            return [dict(id=r['id'], kind=r['kind'], subject=r['subject'], body=r['body'], link=link(r),
                         created=r['created_epoch'], batch=r['batch']) for r in rows if accessible(con, p, r['conversation_id'])]

    def dispatch(self, p, kind, channel, adapter):
        """Claim before I/O. On process loss a sending batch requires reconciliation, never blind replay."""
        scope = (p.account_id, p.actor_id)
        batch, now = uuid.uuid4().hex, int(self.clock())
        items = []
        with self.coordinator.transaction() as con:
            self.store._authorize(con, p)
            settings = self._settings(con, p, kind)
            rows = con.execute("""SELECT o.* FROM notification_outbox o JOIN notification_delivery d USING(account_id,actor_id,id)
                WHERE account_id=? AND actor_id=? AND kind=? AND channel=? AND state='pending' AND due_epoch<=?
                ORDER BY created_epoch,o.id LIMIT 100""", (*scope, kind, channel, now)).fetchall()
            for row in rows:
                args = (*scope, row['id'], channel)
                where = ' WHERE account_id=? AND actor_id=? AND id=? AND channel=?'
                expired = kind == 'approval' and not con.execute(
                    "SELECT 1 FROM handoffs WHERE account_id=? AND actor_id=? AND id=? AND state='waiting' AND expires_epoch>?",
                    (*scope, row['event_key'], now)).fetchone()
                if kind == 'deadline':
                    parts = row['event_key'].split(':')
                    if len(parts) == 4:
                        task = con.execute('''SELECT t.task_json FROM board_tasks t JOIN connector_connections c
                            ON c.account_id=t.account_id AND c.id=t.connection_id JOIN connector_grants g ON
                            g.account_id=t.account_id AND g.connection_id=t.connection_id AND g.resource_id=t.board
                            WHERE t.account_id=? AND t.connection_id=? AND t.id=? AND c.state='connected' AND g.resource_kind='board' ''',
                            (p.account_id, parts[0], parts[1])).fetchone()
                        data = json.loads(task[0])['data'] if task else {}
                        expired = (str(data.get('due_epoch')) != parts[2] or data.get('status') == 'done'
                                   or (parts[3] == 'soon' and int(parts[2]) <= now))
                if expired or channel not in settings['channels'] or not accessible(con, p, row['conversation_id']):
                    con.execute("UPDATE notification_delivery SET state='cancelled'" + where, args)
                    continue
                when = due(settings, row['created_epoch'], now, row['urgent'])
                if when > now:
                    con.execute('UPDATE notification_delivery SET due_epoch=?' + where, (when, *args))
                    continue
                con.execute("UPDATE notification_delivery SET state='sending',batch=?,attempts=attempts+1" + where, (batch, *args))
                items.append(dict(subject=row['subject'], link=link(row)))
                if settings['cadence'] == 'immediate':
                    break
        if not items:
            return 0
        try:
            ok = adapter(p, kind, batch, items) is True
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning('notification.dispatch %s', type(exc).__name__)
            ok = False
        with self.coordinator.transaction() as con:
            con.execute("""UPDATE notification_delivery SET state=?,receipt=? WHERE account_id=? AND actor_id=? AND batch=? AND state='sending'""",
                        ('delivered' if ok else 'uncertain', batch if ok else None, *scope, batch))
        return len(items) if ok else 0
