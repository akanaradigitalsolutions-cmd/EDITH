import unittest, tempfile, shutil
from pathlib import Path
import brain as b
class TestBrain(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.addCleanup(setattr,b,'VAULT',b.VAULT)
        b.VAULT=Path(t.name)/'Mac'
        b.init()
    def test_memory(self):
        b.queue('remember','Hotels','Vila cantik 🌴')
        b.init()
        self.assertEqual(b.notes()[0]['text'].strip(),'Vila cantik 🌴')
        with self.assertRaises(ValueError): b.save('../','test')
    def test_stale(self):
        j=b.queue('add',text='A')[0]
        p=next(b.folder('Tasks').glob('*.md'))
        p.write_text(p.read_text()+'Edited')
        with self.assertRaises(ValueError): b.queue('Approve',j['id'],version=j['version'])
    def test_offline(self):
        j=b.queue('add',text='B')[0]
        mac=b.VAULT
        win=mac.parent/'Win'
        shutil.copytree(mac,win)
        b.queue('Approve',j['id'],version=j['version'])
        b.VAULT=win
        b.queue('Reject',j['id'],version=j['version'])
        shutil.copytree(mac,win,dirs_exist_ok=True)
        self.assertTrue(b.jobs()[0]['state'].startswith('Conflict'))
    def test_duplicate(self):
        j=b.queue('add',text='C',offset=22)[0]
        self.assertEqual(len(b.queue('add',text='C',offset=22)),1)
        b.queue('Approve',j['id'],version=j['version'])
        with self.assertRaises(ValueError): b.queue('Approve',j['id'],version=j['version'])
        p=next(b.folder('Tasks').glob('*.md'))
        p.write_text(p.read_text()+'Edited')
        self.assertTrue(b.jobs()[0]['state'].startswith('Conflict'))
if __name__=='__main__': unittest.main()
