import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import astra,brain,mac_actions as actions,rate_workflow as workflow


class Rates(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        vault=patch.object(brain,'VAULT',Path(tmp.name))
        vault.start()
        self.addCleanup(vault.stop)
        brain.init()
        workflow._sessions.clear()
        self.stay=dict(hotel="Hotel Test",arrival="2027-03-01",departure="2027-03-03",adults=2)
        self.data=dict(action="saveRate",room="Suite with breakfast",total=3000000,checked=True,tax="included")

    def approved(self):
        ref=actions.preview("rates",self.stay)["ref"]
        with patch.object(actions,"launch",return_value="Opened"):
            run=actions.handle(dict(action="run",ref=ref,hotel="Spoof"))
        return run["workflow"]["token"]

    def test_binding(self):
        token=self.approved()
        self.stay["hotel"]="Changed"
        data=dict(self.data,token=token,hotel="Spoof")
        self.assertEqual(list(brain.records("Reports")),[])
        result=actions.handle(data)["report"]
        self.assertIn("Hotel Test",result)
        self.assertIn("IDR 1,500,000",result)
        self.assertNotIn("Spoof",result)
        self.assertRaises(ValueError,actions.handle,data)
        self.assertEqual(len(list(brain.records("Reports"))),1)

    def test_bad_input(self):
        token=self.approved()
        for change in [dict(checked=False),dict(room=" "),dict(total=True),dict(total=-2),dict(tax="fake")]:
            self.assertRaises(ValueError,actions.handle,dict(self.data,token=token,**change))
        with patch("rate_workflow.time.monotonic",return_value=float("inf")):
            self.assertRaises(ValueError,actions.handle,dict(self.data,token=token))
        self.assertEqual(list(brain.records("Reports")),[])

    def test_failed_launch(self):
        ref=actions.preview("rates",self.stay)["ref"]
        with patch.object(actions,"launch",side_effect=ValueError):
            self.assertRaises(ValueError,actions.handle,dict(action="run",ref=ref))
        self.assertFalse(workflow._sessions)


class Cloud(unittest.TestCase):
    @patch("astra.http.client.HTTPSConnection")
    def test_off(self,connection):
        with patch.object(astra,"_KEY",""):
            self.assertRaises(ValueError,astra.ask,dict(question="Hi",confirmed=True))
        with patch.object(astra,"_KEY","fake"):
            for data in [dict(question="Hi"),dict(question="x"*1601,confirmed=True)]:
                self.assertRaises(ValueError,astra.ask,data)
        connection.assert_not_called()

    @patch("astra._KEY","fake")
    @patch("astra.http.client.HTTPSConnection")
    def test_explicit_text_only(self,connection):
        response=connection.return_value.getresponse.return_value
        response.status=200
        response.read.return_value=json.dumps(dict(status="completed",output=[dict(type="message",
            content=[dict(type="output_text",text="Advice")])])).encode()
        self.assertEqual(astra.ask(dict(question="Hi",confirmed=True,history="private"))["answer"],"Advice")
        request=connection.return_value.request.call_args.args
        self.assertEqual(request[:2],("POST","/v1/responses"))
        self.assertEqual(json.loads(request[2]),dict(input="Hi",model="gpt-6.3-astra",store=False,max_output_tokens=1200))
        response.status=401
        self.assertRaisesRegex(ValueError,"401",astra.ask,dict(question="Hi",confirmed=True))
