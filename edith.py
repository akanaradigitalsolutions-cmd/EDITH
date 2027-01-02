"""EDITH practice queue. No task execution."""
import voice
import hotel_lookup
import mac_actions
import local_ai
import astra
import chatgpt_plan
import transfer, sys, subprocess, zipfile, zlib
import os, pathlib, json, secrets, threading, time, urllib.request, webbrowser
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from brain import init, queue, notes, VAULT, folder

ROOT=pathlib.Path(__file__).resolve().parent

KEY=secrets.token_urlsafe(32)
BOT=os.getenv('EDITH_BOT_TOKEN')
OWNER=os.getenv('EDITH_OWNER_ID')
status='Off'
def telegram(method,**params):
    request=urllib.request.Request('https://api.telegram.org/bot'+BOT+'/'+method,json.dumps(params).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=32) as response:
        return json.load(response)['result']

def handle(update):
    m=update.get('message',{})
    offset=update['update_id']+1
    chat=m.get('chat',{})
    if not OWNER or chat.get('type')!='private' or str(chat.get('id'))!=OWNER or str(m.get('from',{}).get('id'))!=OWNER:
        queue(offset=offset)
        return
    text=m.get('text','').strip()
    cmd,_,arg=text.partition(' ')
    try:
        if cmd in ('/approve','/reject'):
            key,_,rev=arg.strip().partition('.')
            queue(cmd[1:].title(),key,offset=offset,version=rev)
            return 'Practice decision saved. No task executed.'
        if cmd=='/pending':
            jobs=queue(offset=offset)
            return '\n'.join(j['id']+'.'+j['version']+' '+j['text'] for j in [j for j in jobs if j['state']=='Pending'][:6]) or 'No pending requests.'
        if not text or text.startswith('/'):
            queue(offset=offset)
            return 'Sandbox only. Send a text task, /pending, /approve ID or /reject ID. Use phone keyboard dictation for voice.'
        job=queue('add',text=text,source='Telegram',offset=offset)[0]
        return 'Practice queue · '+job['id']+'.'+job['version']+'\n'+job['text']
    except ValueError:
        queue(offset=offset)
        return 'Check pending ID or use 1–500 characters.'

def poll():
    global status
    while True:
        try:
            cursor=folder('Conversations')/'Telegram cursor.md'
            offset=int(cursor.read_text().split()[-1]) if cursor.exists() else 0
            updates=telegram('getUpdates',offset=offset,timeout=18,allowed_updates=['message'])
            status='Connected'
            for u in updates:
                reply=handle(u)
                if reply: telegram('sendMessage',chat_id=OWNER,text=reply)
        except Exception:
            status='Connection error'
            time.sleep(10)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path in ('/tasks.js','/plan.js','/actions.js','/voice-ui.js','/wake-meter.js','/wake.js') and self.headers.get('Host')==host:
            return self.send((ROOT/self.path[1:]).read_bytes(),'text/javascript; charset=utf-8')
        if self.path!='/' or self.headers.get('Host')!=host: return self.send_error(404)
        self.send((ROOT/'EDITH.html').read_bytes(),'text/html; charset=utf-8')
    def do_POST(self):
        if self.path not in ('/rate-image','/actions','/wake-en-US','/wake-id-ID','/speech','/listen-en-US','/listen-id-ID','/lm','/jobs','/snapshot','/preview','/import','/finder') or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('Authorization')!='Bearer '+KEY: return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if self.path=='/rate-image':
                if not 0<size<=8_000_000: raise ValueError()
                prices=hotel_lookup.visible_prices(self.rfile.read(size))
                return self.send(json.dumps(dict(prices=prices)).encode(),'application/json')
            if self.path.startswith(('/listen-','/wake-')):
                if not 0<size<=4_000_000: raise ValueError()
                try:
                    text=voice.transcribe(self.rfile.read(size),self.path[-5:])
                except Exception:
                    return self.send_error(422)
                return self.send(json.dumps(voice.wake_result(text) if self.path.startswith('/wake-') else dict(text=text)).encode(),'application/json')
            if self.path=='/snapshot':
                return self.send(transfer.snapshot(),'application/zip')
            if self.path=='/finder' and sys.platform=='darwin':
                subprocess.run(['/usr/bin/open',str(VAULT)],check=True)
                return self.send(b'{}','application/json')
            if self.path in ('/preview','/import'):
                if not 0<size<=transfer.LIMIT: raise ValueError()
                report=transfer.inspect_zip(self.rfile.read(size),self.path=='/import')
                return self.send(json.dumps(report).encode(),'application/json')
            if not 0<size<=24000: raise ValueError()
            body=json.loads(self.rfile.read(size))
            if self.path=='/actions':
                try:
                    result=mac_actions.handle(body)
                except ValueError as exc:
                    result=dict(error=str(exc))
                except Exception:
                    result=dict(error="Action failed. Check that the app and Playwright are installed.")
                return self.send(json.dumps(result).encode(),'application/json')
            if self.path=='/speech':
                return self.send(voice.speak(body['text'],body['lang']),'audio/wav')
            if self.path=='/lm':
                try:
                    if body['action'].startswith('plan'):
                        try:
                            result=chatgpt_plan.handle(body)
                        except chatgpt_plan.Problem as exc:
                            result=dict(error=str(exc))
                        except Exception:
                            result=dict(error="ChatGPT connection failed. Check usage before retrying.")
                    elif body['action']=='astraStatus':
                        result=dict(enabled=astra.configured())
                    elif body['action']=='astra':
                        result=astra.ask(body)
                    elif body['action']=='models':
                        result=dict(models=local_ai.models())
                    elif body['action']=='interpret':
                        result=local_ai.interpret(body)
                    else:
                        result=local_ai.ask(body)
                except ValueError as exc:
                    result = dict(error=str(exc))
                except (KeyError, TypeError, AttributeError, IndexError):
                    result = dict(error='Unexpected local model response.')
                return self.send(json.dumps(result).encode(),'application/json')
            jobs=queue(body['action'],body['id'],body['text'],version=body.get('version',''))
        except (KeyError,ValueError,TypeError,OSError,subprocess.CalledProcessError,zipfile.BadZipFile,zlib.error,EOFError): return self.send_error(400)
        self.send(json.dumps(dict(jobs=jobs,telegram=status,notes=notes(),vault=str(VAULT),mac=sys.platform=='darwin',obsidian=(VAULT/'.obsidian').is_dir())).encode(),'application/json')

if __name__=='__main__':
    voice_python=ROOT/'.venv-voice/bin/python'
    if sys.platform=='darwin' and voice_python.is_file() and pathlib.Path(sys.prefix)!=voice_python.parent.parent:
        os.execv(str(voice_python),[str(voice_python),str(ROOT/'edith.py'),*sys.argv[1:]])
    init()
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        host='127.0.0.1:'+str(server.server_port)
        if BOT and OWNER and OWNER.isdecimal():
            status='Connecting'
            threading.Thread(target=poll,daemon=True).start()
        url='http://'+host+'/#'+KEY
        if '--native' in sys.argv:
            def watch_parent():
                try:
                    sys.stdin.buffer.read()
                finally:
                    server.shutdown()
            threading.Thread(target=watch_parent,daemon=True).start()
            print(url,flush=True)
        else:
            print('EDITH 1.2.1 • Dashboard opening. Press Ctrl+C to stop.',flush=True)
            if not webbrowser.open(url): print('Private dashboard URL:',url)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
