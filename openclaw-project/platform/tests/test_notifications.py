from datetime import datetime
from zoneinfo import ZoneInfo

from agentai_platform.notifications import Notifications, defaults, due
from agentai_platform.security import NotFound
from agentai_platform.retention import sweep
from tests.test_schedule_engine import Base


class NotificationTests(Base):
    def setUp(self):
        super().setUp()
        self.service = Notifications(self.store, clock=lambda: self.now)
        self.calls = []

    def send(self, p, kind, batch, items):
        self.calls.append(items)
        return True

    def test_dedup_scope_receipt_restart(self):
        n = self.service
        ident = n.enqueue(self.a, 'failure', 'job', 'sensitive')
        self.assertEqual(ident, n.enqueue(self.a, 'failure', 'job'))
        n.cancel(self.b, ident)
        self.assertEqual(n.dispatch(self.a, 'failure', 'in_app', self.send), 1)
        self.assertEqual(Notifications(self.store).dispatch(self.a, 'failure', 'in_app', self.send), 0)
        self.assertEqual(n.inbox(self.b), [])
        self.assertEqual(n.inbox(self.a)[0]['body'], 'sensitive')
        self.assertNotIn('sensitive', str(self.calls))
        with self.assertRaises(NotFound):
            n.enqueue(self.b, 'failure', 'x', conversation='other')
        sweep(self.store, now=self.now + 31 * 86400)
        self.assertEqual(n.inbox(self.a), [])

    def test_quiet_over_gap_and_fold(self):
        zone = ZoneInfo('America/Los_Angeles')
        opts = dict(defaults('approval'), zone=zone.key, quiet=[1320, 150])
        for month, day, end in [(3, 8, 3), (11, 1, 2)]:
            start = int(datetime(2026, month, day, 1, 15, tzinfo=zone).timestamp())
            self.assertEqual(due(opts, start, start, True), start)
            self.assertEqual(datetime.fromtimestamp(due(opts, start, start, False), zone).hour, end)

    def test_email_digest_and_preference_change(self):
        n = self.service
        opts = dict(defaults('watch'), channels=['email'], cadence='hourly')
        n.configure(self.a, 'watch', opts)
        for key in ['one','two']:
            n.enqueue(self.a, 'watch', key)
        self.assertEqual(n.dispatch(self.a, 'watch', 'email', self.send), 0)
        self.now += 3600
        self.assertEqual(n.dispatch(self.a, 'watch', 'email', self.send), 2)
        self.assertEqual(len(self.calls), 1)
        n.enqueue(self.a, 'watch', 'three')
        n.configure(self.a, 'watch', dict(opts, channels=[]))
        self.now += 3600
        self.assertEqual(n.dispatch(self.a, 'watch', 'email', self.send), 0)
        self.assertEqual(n.preferences(self.b)['watch'], defaults('watch'))

    def test_ambiguous_send_never_replayed(self):
        self.service.enqueue(self.a, 'deadline', 'job')
        def lost(*args):
            raise TimeoutError()
        for adapter in (lost, self.send):
            self.assertEqual(self.service.dispatch(self.a, 'deadline', 'in_app', adapter), 0)
        self.assertFalse(self.calls)

    def test_invalid_input(self):
        for change in [dict(zone='../outside'), dict(quiet=[24,24]), dict(quiet=[-1,3]), dict(channels=['text']), dict(urgent='yes')]:
            with self.assertRaises(ValueError):
                self.service.configure(self.a, 'watch', dict(defaults('watch'), **change))

    def test_answered_before_digest_is_suppressed(self):
        n = self.service
        with self.store.connect() as con:
            con.execute("""INSERT INTO handoffs(account_id,actor_id,id,kind,state,created_epoch,expires_epoch)
                           VALUES ('a','actor-a','approval1','action_approval','waiting',?,?)""", (self.now, self.now + 3600))
        n.enqueue(self.a, 'approval', 'approval1')
        with self.store.connect() as con:
            con.execute("UPDATE handoffs SET state='answered' WHERE id='approval1'")
        self.assertEqual(n.dispatch(self.a, 'approval', 'in_app', self.send), 0)
        self.assertEqual(self.calls, [])
