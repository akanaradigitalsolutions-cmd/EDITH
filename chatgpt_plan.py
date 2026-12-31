"""ChatGPT plan access for the local Mac dashboard. No vault or execution tools."""
import base64
import hashlib
import http.client
import json
import os
import secrets
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

ROOT = Path.home() / "Library/Application Support/EDITH/ChatGPT"
AUTH = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
SCOPE = "chatgpt.tokens.use.direct"
NEW = "dynamic_agent_client"
LOCK = threading.Lock()
cancel = threading.Event()
login = None
notice = ""
catalog = {}


class Problem(Exception):
    pass


@contextmanager
def exclusive():
    import fcntl
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid != os.getuid():
        raise Problem("Check the private ChatGPT folder.")
    ROOT.chmod(0o700)
    with (ROOT / "session.lock").open("a") as guard:
        try:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Problem("Another EDITH request is in progress.")
        yield


def load():
    path = ROOT / "accounts.json"
    if not path.exists():
        return {"host":uuid.uuid4().urn, "accounts":{}, "active":""}
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise Problem("The ChatGPT account file must be private.")
    return json.loads(path.read_text())


def save(data):
    with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, delete=False) as out:
        try:
            json.dump(data, out)
            out.flush()
            os.fsync(out.fileno())
            os.replace(out.name, ROOT / "accounts.json")
        finally:
            Path(out.name).unlink(missing_ok=True)


def stream_answer(response):
    pieces=[]
    size=0
    for raw in response:
        size+=len(raw)
        if size>8000000:
            break
        if not raw.startswith(b"data:"):
            continue
        line=raw[5:].strip()
        if line==b"[DONE]":
            break
        event=json.loads(line)
        kind=event.get("type")
        if kind=="response.output_text.delta":
            pieces.append(event["delta"])
        elif kind=="response.completed":
            result=event["response"]
            if result.get("status") not in (None,"completed"):
                break
            reply="".join(pieces).strip()
            if not reply:
                reply="\n".join(c["text"] for m in result.get("output",[]) if m.get("type")=="message"
                                for c in m.get("content",[]) if c.get("type")=="output_text")
            if reply:
                return dict(answer=reply,tokens=(result.get("usage") or {}).get("total_tokens"))
            break
        elif kind in ("error","response.failed","response.incomplete"):
            break
    raise Problem("Incomplete response. Check ChatGPT usage before retrying.")


def request(path,form=None,access=None,payload=None):
    headers={}
    body=None
    if form is not None:
        body=urlencode(form)
        headers["Content-Type"]="application/x-www-form-urlencoded"
    if access:
        headers["Authorization"]="Bearer "+access
    if payload is not None:
        body=json.dumps(payload)
        headers.update({"Content-Type":"application/json","Accept":"text/event-stream"})
    conn=http.client.HTTPSConnection("api.openai.com" if access else "auth.openai.com",
                                     timeout=100 if payload else 15)
    try:
        conn.request("GET" if body is None else "POST",path,body,headers)
        r=conn.getresponse()
        if r.status==429:
            raise Problem("Plan limit reached. Check Manage usage or continue locally.")
        if r.status in (401,403):
            raise Problem("Access denied. Reconnect and check plan permissions.")
        if r.status!=200:
            raise Problem(f"OpenAI returned HTTP {r.status}. Check your account or reconnect.")
        if payload is not None:
            return stream_answer(r)
        raw=r.read(2000000)
        return json.loads(raw) if raw else {}
    finally:
        conn.close()


def identity(token,client,nonce):
    import jwt
    key=jwt.PyJWKClient(AUTH+"/.well-known/jwks.json",timeout=15).get_signing_key_from_jwt(token)
    claims=jwt.decode(token,key.key,algorithms=["RS256"],audience=client,issuer=AUTH,
                      options={"require":["sub","nonce","exp","iss","aud"]})
    if not claims["sub"] or claims["nonce"]!=nonce or claims.get("azp",client)!=client:
        raise Problem("Sign-in identity did not match this request.")
    return claims


def receive(path,state,issued):
    url=urlsplit(path)
    args=parse_qs(url.query)
    if url.path!="/auth/callback" or args.get("state")!=[state]:
        return None
    if "error" in args:
        return {"error":"ChatGPT authorization declined."}
    ids=args.get("client_id",[issued])
    codes=args.get("code",[])
    if len(ids)!=1 or not ids[0] or ids[0]==NEW or (issued and issued!=ids[0]) or len(codes)!=1:
        return {"error":"Incomplete or mismatched registration. Try again."}
    return dict(client_id=ids[0],code=codes[0])


def authorize(host,issued):
    state,nonce,verifier=(secrets.token_urlsafe(48) for _ in range(3))
    result={}
    class Callback(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def setup(self):
            super().setup()
            self.connection.settimeout(3)
        def do_GET(self):
            if self.headers.get("Host")!=authority:
                return self.send_error(400)
            values=receive(self.path,state,issued)
            if not values:
                return self.send_error(400)
            result.update(values)
            self.send_response(200)
            self.send_header("Cache-Control","no-store")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Type","text/plain")
            self.end_headers()
            self.wfile.write(b"Return to EDITH to check sign-in. You can close this tab.")
    with HTTPServer(("127.0.0.1",0),Callback) as server:
        authority=f"127.0.0.1:{server.server_port}"
        uri="http://"+authority+"/auth/callback"
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        params=dict(client_id=issued or NEW,ext_agent_host_id=host,redirect_uri=uri,response_type="code",
                    scope="openid profile email offline_access resource.invoke "+SCOPE,
                    resource=RESOURCE,state=state,nonce=nonce,code_challenge_method="S256",code_challenge=challenge)
        if not issued:
            params["agent_name_hint"]="EDITH"
        if not webbrowser.open(AUTH+"/api/accounts/authorize?"+urlencode(params)):
            raise Problem("Could not open the system browser.")
        server.timeout=0.4
        limit=time.monotonic()+180
        while not result and not cancel.is_set() and time.monotonic()<limit:
            server.handle_request()
    if cancel.is_set() or not result:
        raise Problem("Sign-in cancelled or expired.")
    if "error" in result:
        raise Problem(result["error"])
    tokens=request("/api/accounts/oauth/token",form=dict(**result,grant_type="authorization_code",
                   code_verifier=verifier,redirect_uri=uri,resource=RESOURCE))
    return result["client_id"],identity(tokens["id_token"],result["client_id"],nonce),tokens


def update(account,tokens):
    scopes=tokens.get("scope",account.get("scope",""))
    if SCOPE not in scopes.split() or not tokens.get("access_token") or tokens.get("token_type","Bearer").lower()!="bearer":
        raise Problem("ChatGPT plan usage was not granted. Check eligibility and consent.")
    account.update(access=tokens["access_token"],refresh=tokens.get("refresh_token") or account.get("refresh"),
                   scope=scopes,expires=time.time()+int(tokens["expires_in"]))


def sign_in(issued):
    global notice
    try:
        with exclusive():
            data=load()
            save(data)
            client,claims,tokens=authorize(data["host"],issued)
            account=data["accounts"].setdefault(client,{})
            if account.get("sub",claims["sub"])!=claims["sub"] or cancel.is_set():
                raise Problem("Account changed or cancelled. Choose Add account to switch.")
            update(account,tokens)
            account.update(sub=claims["sub"],email=claims.get("email") or "ChatGPT")
            data["active"]=client
            save(data)
            catalog.clear()
            notice="ChatGPT connected. Choose a model for approved requests."
    except Problem as error:
        notice=str(error)
    except Exception:
        notice="Sign-in could not be verified. Check the connection and try again."


def token(data,client,account):
    if not account.get("access") or SCOPE not in account.get("scope","").split():
        raise Problem("Reconnect this account to use your plan.")
    if account["expires"]<=time.time()+90:
        if not account.get("refresh"):
            raise Problem("Session expired. Reconnect this account.")
        fresh=request("/api/accounts/oauth/token",form=dict(client_id=client,grant_type="refresh_token",
                      refresh_token=account["refresh"],resource=RESOURCE))
        update(account,fresh)
        save(data)
    return account["access"]


def disconnect(client,account):
    revoked=False
    if account.get("refresh"):
        for delay in (0,1):
            try:
                time.sleep(delay)
                request("/api/accounts/oauth/revoke",form=dict(token=account["refresh"],
                        token_type_hint="refresh_token",client_id=client))
                revoked=True
                break
            except Exception:
                continue
    for key in ("access","refresh","expires","scope"):
        account.pop(key,None)
    return "Signed out." if revoked else "Signed out locally. Confirm disconnection in ChatGPT settings."


def handle(body):
    global login,notice
    action=body["action"]
    if sys.platform!="darwin":
        raise Problem("ChatGPT plan sign-in is available on Mac.")
    if action=="planUsage":
        webbrowser.open("https://chatgpt.com/settings/usage")
        return {}
    if not LOCK.acquire(False):
        raise Problem("Another ChatGPT request is running.")
    try:
        if login and login.is_alive():
            if action=="planCancel":
                cancel.set()
            return dict(pending=True)
        with exclusive():
            data=load()
            accounts=data["accounts"]
            client=body.get("client","")
            if action=="planCancel":
                return dict(pending=False)
            if action=="planStatus":
                return dict(active=data["active"],accounts=[dict(id=k,label=v["email"]+" · "+k[-6:],
                            connected=bool(v.get("access"))) for k,v in accounts.items()],message=notice,
                            welcome=bool(data["active"] and not data.get("welcomed")))
            if action=="planWelcome":
                data["welcomed"]=True
                save(data)
                return {}
            if action=="planLogin":
                try:
                    import jwt,cryptography
                except ImportError:
                    raise Problem("Install PyJWT with cryptography using the README instructions.")
                if client and client not in accounts:
                    raise Problem("Unknown account.")
                cancel.clear()
                notice=""
                login=threading.Thread(target=sign_in,args=(client,),daemon=True)
                # Release the file lock before the worker opens its own session.
                start=login
            else:
                if client not in accounts:
                    raise Problem("Select an account first.")
                account=accounts[client]
                if action=="planSelect":
                    data["active"]=client
                    catalog.clear()
                    notice=""
                    save(data)
                    return {}
                if client!=data["active"]:
                    raise Problem("Account changed. Refresh before sending.")
                if action=="planLogout":
                    notice=disconnect(client,account)
                    data["active"]=""
                    catalog.clear()
                    save(data)
                    return {}
                if action=="planModels":
                    models=request("/v1/models",access=token(data,client,account))["models"]
                    catalog[client]={m["slug"]:m["display_name"] for m in models if m.get("visibility")=="list"}
                    return dict(models=catalog[client])
                if action=="planAsk":
                    text=body.get("question")
                    model=body.get("model")
                    if (body.get("confirmed") is not True or model not in catalog.get(client,{})
                        or not isinstance(text,str) or not text.strip() or len(text)>2400):
                        raise Problem("Review the question and select an available model.")
                    return request("/v1/responses",access=token(data,client,account),
                                   payload=dict(model=model,input=[dict(role="user",content=text)],
                                                store=False,stream=True))
                raise Problem("Unknown ChatGPT action.")
        start.start()
        return dict(pending=True)
    finally:
        LOCK.release()
