"""Board snapshots stay inside their originating connection and grant."""
import json
import time
from datetime import date
from .boards import PROVIDERS
from .connector_kit import ConnectorFault
from .lifecycle.coordinator import Coordinator
from .security import require


def summarize(rows, groups, now):
    tasks = {r['id']: json.loads(r['task_json']) for r in rows}
    result = []
    for row in rows:
        item = tasks[row['id']]
        data = item['data']
        reasons = []
        done = data['status'] == 'done'
        deadline = data['due_epoch']
        if not done:
            if data['status'] == 'blocked':
                reasons.append('Marked blocked on the board')
            for dep in data['dependencies']:
                related = tasks.get(str(dep))
                if related and related['data']['status'] != 'done':
                    overdue = (related['data']['due_epoch'] or now) < now
                    reasons.append(('Overdue prerequisite ' if overdue else 'Open prerequisite ') + related['title'])
        state = 'done' if done else 'blocked' if reasons else data['status']
        result.append(dict(**item, history=json.loads(row['history_json']), commitment=row['commitment_id'],
                           changed=item['version'] != row['reported_version'], state=state, reasons=reasons,
                           overdue=not done and deadline is not None and deadline < now,
                           upcoming=not done and deadline is not None and now <= deadline <= now + 7 * 86400))
    milestones = []
    by_name = {}
    for item in result:
        if item['data']['milestone']:
            by_name.setdefault(item['data']['milestone'], []).append(item['id'])
    for group in [dict(name=name, target=None, members=json.dumps(ids)) for name, ids in by_name.items()] + list(groups):
        ids = set(json.loads(group['members']))
        members = [r for r in result if r['id'] in ids]
        if not members:
            continue
        state = 'at risk' if len(members) != len(ids) or any(m['overdue'] or m['reasons'] for m in members) else (
            'done' if all(m['state'] == 'done' for m in members) else 'on track')
        milestones.append(dict(name=group['name'], target=group['target'], state=state, sources=[m['data']['link'] for m in members]))
    lines = []
    for item in result:
        data = item['data']
        flags = [name for name in ('changed','overdue','upcoming') if item[name]]
        flags.extend(item['reasons'])
        if data['due_epoch']:
            flags.append('due ' + str(data['due_date'] or data['due_epoch']) + ' ' + data['due_zone'])
        lines.append(' · '.join([item['title'], ', '.join(data['owners']) or 'Unassigned', item['state'], *flags, data['link']]))
    for group in milestones:
        lines.append(' · '.join([group['name'], group['state'], *group['sources']]))
    return dict(tasks=result, milestones=milestones, message='\n'.join(lines))


class BoardStatus:
    def __init__(self, store, client, clock=time.time):
        self.store, self.client, self.clock = store, client, clock

    def _check(self, con, p, connection, board):
        self.store._authorize(con, p)
        require(p, 'connection.use', con=con)
        row = con.execute("SELECT service FROM connector_connections WHERE account_id=? AND id=? AND state='connected'",
                          (p.account_id, connection)).fetchone()
        if not row or row[0] not in PROVIDERS or not self.client.connectors.granted(con, p.account_id, connection, 'board', board):
            raise ConnectorFault('not_found')

    def milestone(self, p, connection, board, name, target, members):
        date.fromisoformat(target)
        if not name.strip() or len(name) > 160 or not isinstance(members, list) or not 1 <= len(members) <= 500:
            raise ValueError('milestone')
        with Coordinator(self.store).transaction() as con:
            self._check(con, p, connection, board)
            require(p, 'task.run', con=con)
            ids = {row[0] for row in con.execute('SELECT id FROM board_tasks WHERE account_id=? AND connection_id=? AND board=?',
                                                (p.account_id, connection, board)).fetchall()}
            if any(not isinstance(m, str) or m not in ids for m in members):
                raise ValueError('members')
            con.execute('INSERT OR REPLACE INTO board_milestones VALUES (?,?,?,?,?,?)',
                        (p.account_id, connection, board, name, target, json.dumps(members)))

    def refresh(self, p, connection, board, *, report=False):
        key = p.account_id, connection, board
        if self.client.declaration_for(p, connection).provider not in PROVIDERS:
            raise ConnectorFault('not_found')
        items, page = self.client.list(p, connection, 'board', board)
        now = int(self.clock())
        if not page.complete:
            return dict(complete=False, continuation=page.continuation, message=page.words(), tasks=items, milestones=[])
        with Coordinator(self.store).transaction() as con:
            self._check(con, p, connection, board)
            args = ' WHERE account_id=? AND connection_id=? AND board=?'
            links = {r[0]:r[1] for r in con.execute("""SELECT a.receipt,c.id FROM actions a
                JOIN commitments c ON c.account_id=a.account_id AND c.id=json_extract(a.payload_json,'$.commitment')
                WHERE a.account_id=? AND a.connection_id=? AND a.kind='task.create' AND a.state='done' AND a.verified=1""",
                key[:2]).fetchall()}
            old = {r['id']:r for r in con.execute('SELECT * FROM board_tasks' + args, key).fetchall()}
            for item in items:
                ident, data = item['id'], item['data']
                previous = old.pop(ident, None)
                before = json.loads(previous['task_json'])['data']['due_epoch'] if previous else None
                history = json.loads(previous['history_json']) if previous else []
                if before != data['due_epoch']:
                    history.append(dict(before=before, after=data['due_epoch'], observed=now, actor=data.get('changed_by') or 'Unknown'))
                con.execute("""INSERT INTO board_tasks(account_id,connection_id,board,id,task_json,history_json,seen_epoch)
                    VALUES (?,?,?,?,?,?,?) ON CONFLICT(account_id,connection_id,id) DO UPDATE SET
                    task_json=excluded.task_json, history_json=excluded.history_json, seen_epoch=excluded.seen_epoch""",
                    (*key, ident, json.dumps(item), json.dumps(history), now))
                if ident in links:
                    con.execute('UPDATE board_tasks SET commitment_id=?' + args + ' AND id=?', (links[ident], *key, ident))
            for missing in old:
                con.execute('DELETE FROM board_tasks' + args + ' AND id=?', (*key, missing))
            rows = con.execute('SELECT * FROM board_tasks' + args + ' ORDER BY id', key).fetchall()
            groups = con.execute('SELECT * FROM board_milestones' + args + ' ORDER BY name', key).fetchall()
            summary = summarize(rows, groups, now)
            if report:
                for item in items:
                    con.execute('UPDATE board_tasks SET reported_version=?' + args + ' AND id=?', (item['version'], *key, item['id']))
        return dict(summary, complete=True, as_of=now)
