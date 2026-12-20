"""One explicitly granted project or repository per connection. Use the Phase 3 client for all access."""
from datetime import datetime
import json
import re
from urllib.parse import urlencode

from .commitments import due
from .connector_kit import Declaration, Page, ProviderError, Unanswered, WriteKind, record
from .google_hub import https_request

PROVIDERS = {'asana_board': ('Asana', 'app.asana.com'), 'github_issues': ('GitHub Issues', 'api.github.com')}
FIELDS = 'name,notes,assignee.name,assignee.gid,completed,modified_at,due_on,due_at,parent.gid,dependencies.gid,permalink_url,memberships.project.gid,memberships.section.name'
DATE = re.compile(r'^Lumina due: (\d{4}-\d\d-\d\d)$', re.M)


def valid_board(provider, board):
    if not isinstance(board, str):
        return False
    if provider == 'asana_board':
        return bool(re.fullmatch('[0-9]{1,30}', board))
    return provider == 'github_issues' and bool(re.fullmatch(r'[A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100}', board)) and board.split('/')[1] not in ('.', '..')


def stamp(value):
    return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()) if value else None


def normalize(provider, board, raw, zone):
    if provider == 'asana_board':
        sections = [m.get('section') or {} for m in raw.get('memberships', []) if m['project']['gid'] == board]
        if not sections:
            raise ProviderError(404)
        ident, title, description = raw['gid'], raw['name'], raw.get('notes') or ''
        owner, finished = raw.get('assignee') or {}, raw['completed']
        owners = [owner['name']] if owner.get('name') else []
        owner_ids = [owner['gid']] if owner.get('gid') else []
        milestone = sections[0].get('name')
        status = 'completed' if finished else milestone or 'open'
        version, date, moment = raw['modified_at'], raw.get('due_on'), raw.get('due_at')
        parent = (raw.get('parent') or {}).get('gid')
        dependencies = [d['gid'] for d in raw.get('dependencies') or []]
        url = 'https://app.asana.com/0/' + board + '/' + ident
        priority = None
    else:
        if 'pull_request' in raw or raw.get('repository_url','').lower() != ('https://api.github.com/repos/' + board).lower():
            raise ProviderError(404)
        ident, title, description = str(raw['number']), raw['title'], raw.get('body') or ''
        status, version = raw['state'], raw['updated_at']
        finished = status == 'closed'
        owners = owner_ids = [person['login'] for person in raw.get('assignees', [])]
        labels = [label['name'].lower() for label in raw.get('labels', [])]
        priority = next((v for v in labels if v.startswith('priority:')), None)
        if not finished:
            status = next((v for v in ('blocked','in progress') if v in labels), status)
        milestone = (raw.get('milestone') or {}).get('title')
        match = DATE.search(description)
        date, moment = match[1] if match else None, None
        parent, dependencies = None, []
        url = f'https://github.com/{board}/issues/{ident}'
    mapped = 'done' if finished else {'blocked': 'blocked', 'in progress': 'in progress'}.get(status.lower(), 'open')
    try:
        deadline = stamp(moment) if moment else due(date, zone)[0]
        if deadline is not None and not moment:
            deadline += 59
    except ValueError:
        deadline = None
    return record('task', ident, container=('board', board), version=version, title=title, updated_epoch=stamp(version),
                  data=dict(board=board, description=description, owners=owners, owner_ids=owner_ids, status=mapped,
                            provider_status=status, due_epoch=deadline, due_date=date, due_zone=zone, due_has_time=bool(moment),
                            priority=priority, link=url, parent=parent, dependencies=dependencies, milestone=milestone))


def register(registry, http=https_request):
    for provider, (name, host) in PROVIDERS.items():
        declaration = Declaration(provider, name, auth='token', resource_kinds=('board',), record_kinds=('task',),
            write_kinds=(WriteKind('task.create', 'Create and assign a task', undo='task.close'),
                         WriteKind('task.close', 'Close a task', needs_version=True, irreversible_reason='Closing can notify board members.')),
            version_token='updated_time', hosts=(host,), several_accounts=True, freshness_seconds={'board': 300},
            reason='Bounded project pagination, project membership checks and independent read-back of uncertain writes.',
            disclosure='Read tasks on this board. Creating or closing a task may notify other board members.')
        registry.register(declaration, lambda provider=provider: Board(provider, http))


class Board:
    def __init__(self, provider, http=https_request):
        self.provider, self.http = provider, http
        self.asana = provider == 'asana_board'
        self.host = PROVIDERS[provider][1]

    def _request(self, c, method, path, params=None, body=None):
        if not valid_board(self.provider, c['board']):
            raise ProviderError(400)
        url = 'https://' + self.host + path + ('?' + urlencode(params) if params else '')
        headers = {'Authorization': 'Bearer ' + c['access_token'], 'User-Agent': 'Lumina', 'Content-Type': 'application/json'}
        try:
            status, headers, data = self.http(method, url, headers, json.dumps(body).encode() if body else None, hosts=(self.host,))
            if not 200 <= status < 300:
                raise ProviderError(status)
            result = json.loads(data)
            return result, {k.lower(): v for k, v in headers.items()}
        except ProviderError as error:
            if method != 'GET' and (not error.status or error.status >= 500 or error.status == 408):
                raise Unanswered() from None
            raise
        except (OSError, ValueError):
            if method != 'GET':
                raise Unanswered() from None
            raise ProviderError(0) from None

    def resources(self, credential):
        return [dict(kind='board', id=credential['board'], name=credential['board'])]

    def list(self, c, container, position, limit, record_kind=None):
        board = c['board']
        if tuple(container) != ('board', board) or record_kind not in (None, 'task'):
            raise ProviderError(404)
        if self.asana:
            if position is not None and (not isinstance(position, str) or len(position) > 2048):
                raise ProviderError(400)
            params = dict(limit=min(100, limit), opt_fields=FIELDS)
            if position:
                params['offset'] = position
            result, _ = self._request(c, 'GET', f'/api/1.0/projects/{board}/tasks', params)
            rows, cursor = result['data'], (result.get('next_page') or {}).get('offset')
        else:
            page = 1 if position is None else position
            if type(page) is not int or page < 1:
                raise ProviderError(400)
            result, headers = self._request(c, 'GET', f'/repos/{board}/issues', dict(state='all', per_page=100, page=page))
            rows = [r for r in result if 'pull_request' not in r]
            cursor = page + 1 if 'rel="next"' in headers.get('link','') else None
        return Page([normalize(self.provider, board, r, c['zone']) for r in rows], cursor)

    def search(self, c, query, containers, position, limit):
        scope = ['board', c['board']]
        if containers is not None and scope not in containers:
            raise ProviderError(404)
        page = self.list(c, scope, position, limit)
        return Page([r for r in page.items if query.casefold() in (r['title'] + ' ' + r['data']['description']).casefold()], page.next)

    def read(self, c, record_kind, record_id):
        if record_kind != 'task' or not re.fullmatch('[0-9]{1,30}', str(record_id)):
            raise ProviderError(404)
        if self.asana:
            raw = self._request(c, 'GET', f'/api/1.0/tasks/{record_id}', dict(opt_fields=FIELDS))[0]['data']
        else:
            raw = self._request(c, 'GET', f"/repos/{c['board']}/issues/{record_id}")[0]
        return normalize(self.provider, c['board'], raw, c['zone'])

    def check(self, kind, p):
        if not valid_board(self.provider, p.get('board')) or any(not isinstance(v,str) for v in p.values()):
            raise ValueError('board')
        if kind == 'task.close':
            if set(p) != {'board','id'} or not re.fullmatch('[0-9]{1,30}', p['id']):
                raise ValueError('task')
            return
        if set(p) - {'board','title','description','owner','due','commitment'} or not 1 <= len(p.get('title','').strip()) <= 200:
            raise ValueError('task')
        if len(p.get('description','')) > 8000 or 'Lumina due:' in p.get('description',''):
            raise ValueError('description')
        if p.get('owner') and not re.fullmatch('[0-9]{1,30}' if self.asana else '[a-zA-Z0-9-]{1,39}', p['owner']):
            raise ValueError('owner')
        if p.get('due'):
            datetime.strptime(p['due'], '%Y-%m-%d')

    def container_of(self, c, kind, p):
        return ('board', c['board']) if p['board'] == c['board'] else None

    def target_of(self, kind, p):
        return ('task', p['id']) if kind == 'task.close' else None

    def preview(self, kind, p, before):
        summary = 'Close ' + before['title'] if before else 'Create ' + p['title']
        if not self.asana and p.get('due'):
            summary += '. The due date will appear in the issue description'
        return dict(destination=p['board'], summary=summary + '. Board members and assignees may be notified.', affected=1,
                    changes=[dict(field=k, before=None, after=v) for k,v in p.items()])

    def undo_payload(self, kind, p, before):
        return {'board': p['board']} if kind == 'task.create' else None

    def undo_after(self, kind, undo, result):
        return {**undo, 'id': result['record']['id']}

    def verify(self, kind, p, found):
        if not found:
            return False, 'Task not found'
        data = found['data']
        matches = data['status'] == 'done' if kind == 'task.close' else (
            found['title'] == p['title'] and (not p.get('owner') or p['owner'] in data['owner_ids'])
            and (not p.get('due') or p['due'] == data['due_date'])
            and data['description'].startswith(p.get('description','')))
        return matches, 'Task checked' if matches else 'Task differs from preview'

    def write(self, c, kind, p, **kwargs):
        self.check(kind, p)
        board = c['board']
        if not self.container_of(c, kind, p):
            raise ProviderError(403)
        if kind == 'task.close':
            ident = p['id']
            if self.asana:
                self._request(c, 'PUT', f'/api/1.0/tasks/{ident}', body={'data': {'completed': True}})
            else:
                self._request(c, 'PATCH', f'/repos/{board}/issues/{ident}', body={'state': 'closed'})
        else:
            body = p.get('description', '')
            if self.asana:
                fields = dict(name=p['title'], notes=body, projects=[board])
                if p.get('owner'):
                    fields['assignee'] = p['owner']
                if p.get('due'):
                    fields['due_on'] = p['due']
                result = self._request(c, 'POST', '/api/1.0/tasks', body={'data': fields})[0]
                ident = (result.get('data') or {}).get('gid')
            else:
                if p.get('due'):
                    body += '\n\nLumina due: ' + p['due']
                fields = dict(title=p['title'], body=body)
                if p.get('owner'):
                    fields['assignees'] = [p['owner']]
                result = self._request(c, 'POST', f'/repos/{board}/issues', body=fields)[0]
                ident = result.get('number')
        if not ident:
            raise Unanswered()
        return dict(receipt=str(ident), record=record('task', ident, container=('board', board)))

    def find_effect(self, c, kind, p, key):
        # Neither provider guarantees a negative list query proves absence. Never reissue a lost create.
        if kind == 'task.close' and self.read(c, 'task', p['id'])['data']['status'] == 'done':
            return dict(receipt=p['id'], record=record('task', p['id'], container=('board', c['board'])))
        raise Unanswered()
