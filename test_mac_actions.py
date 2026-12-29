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

    @patch('mac_actions.sys.platform','darwin')
    @patch('hotel_lookup.profiles',return_value={'Example':'Profile 3'})
    @patch('mac_actions.subprocess.run')
    def test_profile_shortcuts(self,run,profiles):
        for key in [*a.SITES,'chrome']:
            plan=a.preview(key,dict(profile='Example',url='https://example.org'))
            self.assertIn('Example',plan['detail'])
            a.handle(dict(action='run',ref=plan['ref'],profile='Other'))
            args=run.call_args.args[0]
            self.assertIn('--profile-directory=Profile 3',args)
            self.assertEqual(args[-1],a.SITES[key][1] if key in a.SITES else 'chrome://newtab/')

    @patch('mac_actions.sys.platform','darwin')
    @patch('hotel_lookup.profiles',return_value={'Example':'Profile 3'})
    @patch('mac_actions.subprocess.run')
    def test_no_profile_fallback(self,run,profiles):
        with self.assertRaises(ValueError):
            a.preview('google',dict(profile='Unknown'))
        plan=a.preview('google',dict(profile='Example'))
        profiles.return_value={}
        with self.assertRaises(ValueError):
            a.handle(dict(action='run',ref=plan['ref']))
        run.assert_not_called()
