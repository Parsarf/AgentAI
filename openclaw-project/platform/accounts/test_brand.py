"""Experience remodel R1: every account page and account email says Lumina, and every page has a way back to the app (findings A2, A11, D3)."""
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.core import mail
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase

TEMPLATES = Path(__file__).resolve().parent / 'templates' / 'accounts'


class AccountPagesSayLumina(TestCase):
    def render(self, name, **context):
        return render_to_string('accounts/' + name, context, request=RequestFactory().get('/account/'))

    def test_no_template_says_agentai(self):
        names = sorted(p.name for p in TEMPLATES.glob('*.html'))
        self.assertIn('base.html', names)
        for name in names:
            self.assertNotIn('AgentAI', (TEMPLATES / name).read_text(), name)

    def test_every_page_people_land_on_leads_back_to_the_app(self):
        pages = [('form.html', {'page': p}) for p in ('login', 'recover', 'reset', 'activate', 'mfa')]
        pages += [('result.html', {'pending': True}), ('result.html', {'password': True}), ('result.html', {}),
                  ('activation_error.html', {'invalid_code': True, 'retry': '/account/activate/'}), ('activation_error.html', {'retry': '/account/reset/'}),
                  ('csrf_error.html', {'retry': '/account/activate/'})]
        for name, context in pages:
            html = self.render(name, **context)
            self.assertIn('href="/app/"', html, (name, context))
            self.assertIn('href="/privacy"', html, (name, context))
            self.assertNotIn('AgentAI', html)
            self.assertNotIn('Classic', html)

    def test_the_words_are_plain(self):
        recover = self.render('form.html', page='recover')
        for words in ('Reset your password', 'Email me a reset code', 'Already have a code? Enter it here'):
            self.assertIn(words, recover)
        reset = self.render('form.html', page='reset')
        self.assertIn('Paste the code from the email we sent you. It works for 15 minutes.', reset); self.assertIn('Change password', reset)
        activate = self.render('form.html', page='activate')
        self.assertIn('Activate your account', activate); self.assertIn('>Activate<', activate)
        done = self.render('result.html', password=True)
        self.assertIn('Your password is set', done); self.assertIn('Sign in to Lumina', done)
        for old in ('Recover account', 'Request instructions', 'Complete verification', 'long verification code'):
            for html in (recover, reset, activate, done):
                self.assertNotIn(old, html)


class AccountMailSaysLumina(TestCase):
    def setUp(self):
        # deliver() reads only these fields; the audit line is patched out below.
        self.user = SimpleNamespace(pk=1, email='person@example.invalid', identity=SimpleNamespace(account_id='a'))

    def test_subjects_and_body(self):
        from .services import deliver
        with mock.patch('accounts.delivery.deliverable', return_value=True), mock.patch('accounts.services.audit'):
            self.assertTrue(deliver(self.user, 'recovery', 'CODE-123', 'req-1'))
            self.assertTrue(deliver(self.user, 'onboarding', 'CODE-456', 'req-2'))
        self.assertEqual([m.subject for m in mail.outbox], ['Your Lumina password reset code', 'Activate your Lumina account'])
        reset, activate = mail.outbox
        self.assertIn('/account/reset/', reset.body); self.assertIn('CODE-123', reset.body); self.assertIn('15 minutes', reset.body)
        self.assertIn('If you did not ask for this, ignore this email.', reset.body)
        self.assertIn('/account/activate/', activate.body)
        for m in mail.outbox:
            self.assertNotIn('AgentAI', m.subject + m.body)
