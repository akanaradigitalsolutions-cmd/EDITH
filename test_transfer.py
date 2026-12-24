import io
import tempfile
import unittest
import zipfile
from pathlib import Path
import brain
from transfer import snapshot, inspect_zip


class TestTransfer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(setattr, brain, "VAULT", brain.VAULT)
        brain.VAULT = Path(temp.name).resolve() / 'A'
        brain.init()

    def test_round_trip(self):
        brain.save('Strategy','Paket liburan 🌴')
        j = brain.queue("add",text="Test",offset=9)[0]
        brain.queue('Approve',j['id'],version=j['version'])
        data = snapshot()
        brain.VAULT = brain.VAULT.parent / 'B'
        brain.init()
        self.assertEqual(len(inspect_zip(data)['new']),3)
        self.assertFalse(brain.notes())
        self.assertEqual(inspect_zip(data,True)['imported'],3)
        self.assertEqual(brain.jobs()[0]['state'],'Approved')
        self.assertEqual(len(brain.notes()),1)
        self.assertEqual(inspect_zip(data,True)['imported'],0)

    def test_preserve_edits(self):
        brain.write('Skills','check','original')
        data = snapshot()
        brain.write('Skills','check','changed')
        self.assertEqual(inspect_zip(data,True)['conflicts'],['Skills/check.md'])
        self.assertEqual(brain.notes()[0]['text'],'changed')

    def test_validate_before_writing(self):
        for name in ['../bad.md','Memory/../../bad.md','Memory/a.py','.obsidian/a.md','Memory/a.md:bad.md','Memory/A.md']:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf,'w') as z:
                z.writestr('Memory/a.md','ok')
                z.writestr(name,'bad')
            with self.assertRaises(ValueError):
                inspect_zip(buf.getvalue(),True)
            self.assertFalse(brain.notes())
