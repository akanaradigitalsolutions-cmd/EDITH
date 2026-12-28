import unittest
from unittest.mock import patch
import mac_actions as a


class Actions(unittest.TestCase):
    def setUp(self):
        a.pending.clear()

    def test_preview_is_not_execution(self):
        with patch.object(a,'launch') as launch:
            ref=a.preview('booking',{})['ref']
            a.handle(dict(action='cancel',ref=ref))
            with self.assertRaises(ValueError):
                a.handle(dict(action='run',ref=ref))
            launch.assert_not_called()

    def test_no_substitution_or_replay(self):
        with patch.object(a,'launch') as launch:
            ref=a.preview('calculator',{})['ref']
            a.handle(dict(action='run',ref=ref,key='agoda'))
            launch.assert_called_once_with('calculator',{})
            with self.assertRaises(ValueError):
                a.handle(dict(action='run',ref=ref))

    def test_expired(self):
        with patch.object(a.time,'monotonic',return_value=0):
            ref=a.preview('demo',dict(base=500,discount=10,floor=400))['ref']
        with patch.object(a.time,'monotonic',return_value=121):
            with self.assertRaises(ValueError):
                a.handle(dict(action='run',ref=ref))

    def test_unknown_and_rates(self):
        with self.assertRaises(ValueError):
            a.preview('https://example.com',{})
        for n in (0,100,True,1.5):
            with self.assertRaises(ValueError):
                a.rate_check(dict(base=100,discount=n,floor=50))
        self.assertEqual(a.rate_check(dict(base=1500000,discount=20,floor=1250000)),
                         'IDR 1,200,000 · Below minimum')
        self.assertIn('Meets minimum',a.rate_check(dict(base=100,discount=20,floor=80)))
