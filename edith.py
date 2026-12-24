"""EDITH practice queue. No task execution."""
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
        if self.path!='/' or self.headers.get('Host')!=host: return self.send_error(404)
        self.send((ROOT/'EDITH.html').read_bytes(),'text/html; charset=utf-8')
    def do_POST(self):
        if self.path!='/jobs' or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('Authorization')!='Bearer '+KEY: return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=24000: raise ValueError()
            body=json.loads(self.rfile.read(size))
            jobs=queue(body['action'],body['id'],body['text'],version=body.get('version',''))
        except (KeyError,ValueError,TypeError,OSError): return self.send_error(400)
        self.send(json.dumps(dict(jobs=jobs,telegram=status,notes=notes(),vault=str(VAULT))).encode(),'application/json')

if __name__=='__main__':
    init()
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        host='127.0.0.1:'+str(server.server_port)
        if BOT and OWNER and OWNER.isdecimal():
            status='Connecting'
            threading.Thread(target=poll,daemon=True).start()
        url='http://'+host+'/#'+KEY
        print('EDITH practice dashboard. Keep this private. Ctrl+C to stop.',url,flush=True)
        webbrowser.open(url)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
