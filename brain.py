"""Plain Markdown vault. No execution or database."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from threading import RLock
from hashlib import sha256
import os, re, secrets

VAULT = Path(os.getenv("EDITH_VAULT") or Path(__file__).resolve().parent / "EDITH Brain").expanduser().resolve()
GROUPS = ("Memory", "Hotels", "Strategy", "Skills", "Lessons", "Reports", "Conversations")
LOCK = RLock()

def folder(name):
    path = VAULT / name
    if path.resolve().parent != VAULT.resolve() or path.is_symlink():
        raise ValueError("Unsafe folder")
    return path

def init():
    for group in (*GROUPS, "Tasks", "Decisions"):
        folder(group).mkdir(parents=True, exist_ok=True)
    home = VAULT / "Home.md"
    if not home.exists():
        with home.open("x", encoding="utf8") as f:
            f.write("# EDITH Brain\n\nEdit knowledge in Obsidian. Use the dashboard to review tasks.\n\n" +
                    "\n".join("- " + g for g in GROUPS) +
                    "\n\nTasks and Decisions hold practice records. Never put secrets here.\n")

def write(group, name, body):
    path = folder(group) / (name + ".md")
    tmp = path.with_suffix("." + secrets.token_hex(8) + ".tmp")
    with tmp.open("x", encoding="utf8") as f:
        f.write(body)
    os.replace(tmp, path)

def records(group):
    for p in folder(group).glob("*.md"):
        if not p.is_symlink() and p.is_file():
            try:
                yield p.stem, p.read_text(encoding="utf-8-sig")
            except FileNotFoundError:
                continue

def stamp():
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="microseconds")

def save(group, text):
    if group not in GROUPS or not isinstance(text,str) or not 0 < len(text.strip()) <= 4000:
        raise ValueError()
    title = re.sub(r'[^\w -]', '', text.strip().splitlines()[0])[:52].strip() or "Note"
    write(group, title + " - " + secrets.token_hex(5), text.strip()+"\n")

def notes():
    return [dict(group=g,name=n,text=t) for g in GROUPS for n,t in records(g)]

def jobs():
    decisions = {}
    for _, body in records("Decisions"):
        match = re.search(r'^Task: (\w+)\nVersion: ([a-f0-9]{64})\nDecision: (Approved|Rejected)$',body,re.M)
        if match:
            key, rev, outcome = match.groups()
            decisions.setdefault(key, []).append((rev,outcome))
    result = []
    for key, body in records("Tasks"):
        rev = sha256(body.encode()).hexdigest()
        head, sep, text = body.partition("\n\n")
        data = dict(line.split(": ",1) for line in head.splitlines() if ": " in line)
        votes = decisions.get(key,[])
        valid = re.fullmatch('[a-f0-9]{16,32}',key) and sep and text.strip()
        if not valid or len(votes)>1 or (votes and votes[0][0]!=rev):
            state = "Conflict — review in Obsidian"
        else:
            state = votes[0][1] if votes else "Pending"
        result.append(dict(id=key,version=rev,state=state,text=text.strip() if valid else body,
                           source=data.get("Source","Vault"),time=data.get("Created","")[:16].replace("T"," ")))
    return sorted(result,key=lambda j:j["time"],reverse=True)

def queue(action="list",id="",text="",source="Dashboard",offset=None,version=""):
    with LOCK:
        if action=="add":
            if not isinstance(text,str) or not 0<len(text.strip())<=500:
                raise ValueError()
            key = secrets.token_hex(8) if offset is None else sha256(str(offset).encode()).hexdigest()[:32]
            if not (folder("Tasks")/(key+".md")).exists():
                write("Tasks",key,f"# Request\nCreated: {stamp()}\nSource: {source}\n\n{text.strip()}\n")
        elif action in ("Approve","Reject"):
            job=next((j for j in jobs() if j["id"]==id),None)
            if not job or job["state"]!="Pending" or job["version"]!=version:
                raise ValueError("Missing, edited or already decided")
            outcome = "Approved" if action=="Approve" else "Rejected"
            write("Decisions",secrets.token_hex(12),
                  f"# {outcome} · [[Tasks/{id}]]\nTask: {id}\nVersion: {version}\nDecision: {outcome}\nRecorded: {stamp()}\n")
        elif action=="remember":
            save(id,text)
        elif action!="list":
            raise ValueError()
        if offset is not None:
            write("Conversations","Telegram cursor",f"Next update: {offset}\n")
        result=jobs()
        if action=="add":
            result.sort(key=lambda j:j["id"]!=key)
        return result
