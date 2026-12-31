import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import chatgpt_plan as plan
import local_ai


class PlanTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for context in [patch.object(plan,"ROOT",Path(tmp.name)/"private"),
                        patch.object(plan,"catalog",{}),patch.object(plan,"notice",""),
                        patch.object(plan,"login",None),patch.object(sys,"platform","darwin")]:
            context.start()
            self.addCleanup(context.stop)
        self.tokens=dict(access_token="test-access",refresh_token="test-refresh",
                         scope=plan.SCOPE,expires_in=3600)
        self.account=dict(sub="user",email="test@example.org")
        plan.update(self.account,self.tokens)
        with plan.exclusive():
            data=plan.load()
            data.update(active="one",accounts={"one":self.account})
            plan.save(data)

    def test_callback_binding(self):
        cb="/auth/callback?state=ok&code=c"
        self.assertIsNone(plan.receive(cb,"other",""))
        self.assertIsNone(plan.receive(cb+"&state=ok","ok",""))
        self.assertIn("error",plan.receive(cb,"ok",""))
        self.assertIn("error",plan.receive(cb+"&error=access_denied","ok","one"))
        self.assertIn("error",plan.receive(cb+"&client_id=two","ok","one"))
        self.assertEqual(plan.receive(cb,"ok","one"),dict(client_id="one",code="c"))

    def test_private_status(self):
        self.assertEqual((plan.ROOT/"accounts.json").stat().st_mode&0o777,0o600)
        self.assertNotIn("test-access",json.dumps(plan.handle({"action":"planStatus"})))
        self.assertRaises(plan.Problem,plan.update,{},dict(self.tokens,scope="openid"))

    def test_sign_in_and_revoke(self):
        with patch.object(plan,"authorize",return_value=("two",dict(sub="other"),self.tokens)):
            plan.handle(dict(action="planLogin"))
            plan.login.join(3)
        self.assertEqual(plan.load()["active"],"two")
        with patch.object(plan,"request") as request:
            plan.handle(dict(action="planLogout",client="two"))
            self.assertEqual(request.call_args.args[0],"/api/accounts/oauth/revoke")
        data=plan.load()["accounts"]
        self.assertIn("access",data["one"])
        self.assertNotIn("access",data["two"])

    def test_wrong_account(self):
        with patch.object(plan,"authorize",return_value=("one",dict(sub="different"),self.tokens)):
            plan.handle(dict(action="planLogin",client="one"))
            plan.login.join(3)
        self.assertEqual(plan.load()["accounts"]["one"],self.account)
        self.assertIn("changed",plan.notice)

    def test_confirmation_and_catalog(self):
        with patch.object(plan,"request",return_value={"models":[
                dict(slug="available",visibility="list",display_name="Available"),
                dict(slug="hidden",visibility="hidden")]}) as request:
            plan.handle(dict(action="planModels",client="one"))
            request.reset_mock()
            data=dict(action="planAsk",client="one",question="Reviewed",model="available",confirmed=True)
            for change in [dict(confirmed=False),dict(model="hidden"),dict(client="two"),dict(question=" ")]:
                self.assertRaises(plan.Problem,plan.handle,dict(data,**change))
            request.assert_not_called()
            plan.handle(dict(data,history="private",notes="vault"))
            self.assertEqual(request.call_args.kwargs["payload"],dict(model="available",stream=True,
                store=False,input=[dict(role="user",content="Reviewed")]))

    def test_refresh(self):
        data=plan.load()
        a=data["accounts"]["one"]
        a["expires"]=0
        with patch.object(plan,"request",return_value=dict(self.tokens,refresh_token="rotated")):
            plan.token(data,"one",a)
        self.assertEqual(plan.load()["accounts"]["one"]["refresh"],"rotated")

    def test_stream(self):
        rows=[b'data: {"type":"response.output_text.delta","delta":"test"}']
        self.assertRaises(plan.Problem,plan.stream_answer,rows)
        rows.append(b'data: {"type":"response.completed","response":{"usage":{"total_tokens":42}}}')
        self.assertEqual(plan.stream_answer(rows),dict(answer="test",tokens=42))

    def test_local_flag(self):
        with patch.object(local_ai,"complete",return_value="Unsure [NEEDS_HELP]"),patch.object(local_ai,"models",return_value=["local"]):
            result=local_ai.ask(dict(model="local",question="What next?"))
            self.assertTrue(result["needsHelp"])
            self.assertEqual(result["answer"],"Unsure")

    def test_browser_callback(self):
        from urllib.parse import parse_qs,urlsplit,urlencode
        import http.client
        import threading
        expected={}
        def browser(url):
            query=parse_qs(urlsplit(url).query)
            expected.update({k:v[0] for k,v in query.items()})
            target=urlsplit(expected["redirect_uri"])
            def callback():
                with_http=http.client.HTTPConnection("127.0.0.1",target.port,timeout=4)
                with_http.request("GET",target.path+"?"+urlencode(dict(
                    state=expected["state"],client_id="issued",code="test")))
                with_http.getresponse().read()
                with_http.close()
            threading.Thread(target=callback,daemon=True).start()
            return True
        with patch.object(plan.webbrowser,"open",side_effect=browser),patch.object(
                plan,"request",return_value=dict(self.tokens,id_token="sample")) as exchange,patch.object(
                plan,"identity",return_value=dict(sub="test")) as verify:
            plan.cancel.clear()
            client,_,_=plan.authorize("host","")
            self.assertEqual(client,"issued")
            self.assertEqual(expected["client_id"],plan.NEW)
            self.assertEqual(expected["resource"],plan.RESOURCE)
            self.assertEqual(expected["code_challenge_method"],"S256")
            form=exchange.call_args.kwargs["form"]
            self.assertEqual(form["redirect_uri"],expected["redirect_uri"])
            self.assertEqual(form["client_id"],client)
            self.assertNotIn("client_secret",form)
            verify.assert_called_once_with("sample",client,expected["nonce"])
