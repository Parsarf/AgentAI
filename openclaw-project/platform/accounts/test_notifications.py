from unittest.mock import patch
from django.test import TestCase
from agentai_platform.notifications import defaults, Notifications
from agentai_platform.security import Principal
from . import test_chat, wiring
from .models import Identity
from .notifications import deliver_pending


class NotificationsHTTP(TestCase):
    new_client = test_chat.ChatHTTPChecks.new_client
    post = test_chat.ChatHTTPChecks.post
    setUp = test_chat.ChatHTTPChecks.setUp
    conversation = test_chat.ChatHTTPChecks.conversation
    project = test_chat.ChatHTTPChecks.project

    @patch('accounts.notifications.available', return_value=True)
    @patch('accounts.wiring.switch_on', return_value=True)
    def test_scoped_delivery(self, *_):
        a, b = self.clients
        url = '/v1/notifications'
        data = {'kind':'reminder', 'settings':dict(defaults('reminder'), channels=['email','in_app'])}
        self.assertEqual(self.post(a, url, data).status_code, 200)
        self.assertEqual(b.get(url, secure=True).json()['preferences']['reminder']['channels'], ['in_app'])
        p = Principal(self.account_ids[0], str(Identity.objects.get(account_id=self.account_ids[0]).user_id), 'customer')
        conversation = self.conversation()
        Notifications(wiring.store()).enqueue(p, 'reminder', 'one', 'private body', conversation=conversation)
        with patch('accounts.notifications.deliverable', return_value=True), patch('accounts.notifications.send_mail', return_value=1) as mail:
            deliver_pending()
            deliver_pending()
            mail.assert_called_once()
            self.assertNotIn('private body', str(mail.call_args))
            self.assertIn('notifications?kind=reminder', str(mail.call_args))
        self.assertEqual(a.get(url, secure=True).json()['items'][0]['link'], '/app/chat/' + conversation)
        self.assertEqual(b.get(url, secure=True).json()['items'], [])
        self.assertEqual(self.post(a, url, dict(data,account_id=p.account_id)).status_code, 400)
