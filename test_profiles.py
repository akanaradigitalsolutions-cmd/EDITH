import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import hotel_lookup as h


class BusinessProfiles(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        mapping=root/'links.json'
        change=patch.multiple(h,CHROME=root,MAPPING=mapping)
        change.start()
        self.addCleanup(change.stop)
        (root/'Profile 3').mkdir()
        (root/'Profile 3'/'Preferences').touch()
        info={'Profile 3':{'name':'Test','user_name':'private'},'Profile 4':{'name':'Missing'}}
        (root/'Local State').write_text(json.dumps({'profile':{'info_cache':info}}))
        self.link=dict(action='addProfile',name='Test Hotel',directory='Profile 3',display='Test')

    def test_round_trip(self):
        result=h.manage(self.link)
        self.assertEqual(result['choices'],{'Profile 3':'Test'})
        self.assertNotIn('private',str(result))
        self.assertEqual(h.profiles(),{'Test Hotel':'Profile 3'})
        self.assertRaises(ValueError,h.manage,dict(self.link,name='test hotel'))
        h.manage(dict(self.link,action='removeProfile'))
        self.assertEqual(h.profiles(),{})
        self.assertTrue((h.CHROME/'Profile 3'/'Preferences').exists())

    def test_invalid(self):
        for change in [dict(display='Other'),dict(directory='../Profile 3'),dict(name=' ')]:
            self.assertRaises(ValueError,h.manage,dict(self.link,**change))
        self.assertFalse(h.MAPPING.exists())

    def test_manual_link(self):
        (h.CHROME/'Local State').unlink()
        self.assertRaises(ValueError,h.manage,dict(self.link,manual=True,directory='Profile 4'))
        self.assertIn('Test Hotel',h.manage(dict(self.link,manual=True))['profiles'])

    def test_partial_cache(self):
        for folder in ('Default','Profile 19','Guest Profile'):
            (h.CHROME/folder).mkdir()
            (h.CHROME/folder/'Preferences').touch()
        result=h.manage(dict(action='inspectProfiles'))
        self.assertEqual(result['choices'],{'Default':'Default','Profile 3':'Test','Profile 19':'Profile 19'})

    def test_restricted_enumeration(self):
        (h.CHROME/'Default').mkdir()
        (h.CHROME/'Default'/'Preferences').touch()
        (h.CHROME/'Local State').write_text('{}')
        with patch.object(Path,'iterdir',side_effect=PermissionError):
            self.assertEqual(h.discover_profiles({}),{'Default':'Default'})
