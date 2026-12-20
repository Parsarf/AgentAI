from unittest.mock import patch
from . import test_chat, wiring
from django.test import TestCase
from agentai_platform.boards import Board
from agentai_platform.connectors import SyntheticCustody


class BoardHTTP(TestCase):
    setUp = test_chat.ChatHTTPChecks.setUp
    new_client = test_chat.ChatHTTPChecks.new_client
    post = test_chat.ChatHTTPChecks.post

    @patch('accounts.wiring.switch_on', return_value=True)
    @patch('accounts.wiring.boards_on', return_value=True)
    @patch('accounts.wiring.connector_custody', return_value=SyntheticCustody())
    @patch.object(Board, '_request', return_value=([], {}))
    def test_link_and_revoke(self, http, *_):
        a,b = self.clients
        target = {'provider':'github_issues','board':'test/repo','token':'example-secret','zone':'UTC'}
        r = self.post(a, '/v1/boards/link', target)
        self.assertEqual(r.status_code,201,r.content)
        self.assertNotIn(b'example-secret', r.content)
        body = {'connection':r.json()['connection'],'operation':'report','board':'test/repo'}
        self.assertEqual(self.post(a,'/v1/boards/status',body).status_code,200)
        calls = http.call_count
        self.assertEqual(self.post(b,'/v1/boards/status',body).status_code,404)
        self.assertEqual(self.post(a,'/v1/boards/status',dict(body,board='other/repo')).status_code,404)
        self.assertEqual(http.call_count,calls)
        from .boards import refresh_due
        refresh_due(2000000000)
