import json
from agentai_platform import boards
from agentai_platform.connector_kit import ConnectorFault, ProviderError
from tests.connector_fixture import ConnectorBase


class Boards(ConnectorBase):
    def setUp(self):
        super().setUp()
        self.posts = []
        self.lost = False
        self.closed = False

    def register_connectors(self, registry):
        boards.register(registry, self.http)

    def http(self, method, url, headers, body, *, hosts):
        self.assertEqual(headers['Authorization'], 'Bearer test')
        gh = hosts == ('api.github.com',)
        if method == 'POST':
            self.posts.append(json.loads(body))
            if self.lost:
                raise TimeoutError()
        if method in ('PATCH', 'PUT'):
            self.closed = True
        date = '2026-12-01T12:00:00Z'
        if gh:
            obj = dict(title='Invoice', state='closed' if self.closed else 'open', number=2, updated_at=date,
                       body='Review\n\nLumina due: 2026-11-30', repository_url='https://api.github.com/repos/team/project',
                       assignees=[{'login':'alex'}], milestone={'title':'Release'})
            if '/issues?' in url:
                obj = [obj, {'pull_request': {}}]
        else:
            obj = dict(gid='2', name='Invoice', completed=self.closed, modified_at=date, notes='Review', due_on='2026-11-30',
                       assignee={'gid':'111','name':'alex'}, memberships=[{'project':{'gid':'123'},'section':{'name':'Release'}}])
            obj = {'data':[obj] if '/projects/' in url else obj}
        return 200, {}, json.dumps(obj).encode()

    def link(self, provider, board):
        c = self.connectors.connect_declared(self.a, provider, board, tokens=dict(access_token='test', board=board, zone='UTC'))
        self.connectors.set_grants(self.a, c, [dict(kind='board', id=board, access='write')])
        return c

    def test_normalized_results_and_writes(self):
        for provider, board, owner in [('asana_board','123','111'),('github_issues','team/project','alex')]:
            self.closed = False
            c = self.link(provider, board)
            rows, page = self.client.list(self.a, c, 'board', board)
            self.assertTrue(page.complete)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['data']['owners'], ['alex'])
            self.assertEqual(rows[0]['data']['due_epoch'], 1796083199)
            self.assertEqual(self.client.search(self.a, c, 'invoice')[0], rows)
            with self.assertRaises(ConnectorFault):
                self.client.list(self.b, c, 'board', board)
            a = self.do(c, 'task.create', dict(board=board, title='Invoice', description='Review', due='2026-11-30', owner=owner))
            self.assertEqual(a['state'], 'done')
            self.assertTrue(a['verified'])
            self.assertEqual(self.actions.execute(self.a.account_id,a['id']), 'done')
            self.assertEqual(self.do(c, 'task.close', dict(board=board, id='2'))['state'], 'done')
        self.assertEqual(len(self.posts), 2)

    def test_lost_response_does_not_issue_second_create(self):
        self.lost = True
        c = self.link('github_issues','team/project')
        a = self.do(c, 'task.create', dict(board='team/project', title='Invoice'))
        self.assertEqual(a['state'], 'uncertain')
        self.assertEqual(self.actions.reconcile(self.a.account_id, a['id']), 'uncertain')
        self.assertEqual(len(self.posts), 1)

    def test_project_boundary(self):
        c = self.link('asana_board','456')
        with self.assertRaises(ConnectorFault):
            self.client.read(self.a,c,'task','2')
        for s in ['../repo','owner/..','owner/repo?x','a/b/c']:
            self.assertFalse(boards.valid_board('github_issues',s))

    def test_report_and_disconnect(self):
        from agentai_platform.board_status import BoardStatus
        c = self.link('asana_board','123')
        service = BoardStatus(self.store, self.client, clock=lambda: self.now)
        first = service.refresh(self.a, c, '123', report=True)
        self.assertTrue(first['tasks'][0]['overdue'])
        self.assertTrue(first['tasks'][0]['changed'])
        self.assertIn('alex', first['message'])
        self.assertIn('https://app.asana.com/0/123/2', first['message'])
        self.assertEqual(first['milestones'][0]['state'], 'at risk')
        service.milestone(self.a, c, '123', 'My group', '2027-02-01', ['2'])
        self.closed = True
        second = service.refresh(self.a, c, '123')
        self.assertEqual([m['state'] for m in second['milestones']], ['done','done'])
        self.assertFalse(second['tasks'][0]['changed'])
        self.connectors.disconnect(self.a, c)
        for table in ('board_tasks', 'board_milestones'):
            self.assertFalse(self.rows('SELECT * FROM ' + table))
