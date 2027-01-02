"""Guest-facing Booking.com links, with locally configured Chrome profiles."""
from datetime import date, timedelta
from pathlib import Path
import json, os, secrets, threading
import re
from urllib.parse import urlencode

MAPPING = Path(__file__).with_name("chrome-profiles.local.json")
ORIGIN = "https://www.booking.com"
BLUE = "Blue Karma Seminyak"
MONTHS = {word:i for i,words in enumerate([
    "january januari jan","february februari feb","march maret mar","april apr",
    "may mei","june juni jun","july juli jul","august agustus aug agu",
    "september sep","october oktober oct okt","november nov","december desember dec des"
],1) for word in words.split()}


CHROME=Path.home()/"Library/Application Support/Google/Chrome"
PROFILE_LOCK=threading.Lock()


def mappings():
    if not MAPPING.is_file():
        return {}
    entries=json.loads(MAPPING.read_text(encoding="utf8"))
    if not isinstance(entries,dict):
        raise ValueError("Check chrome-profiles.local.json.")
    return entries


def available(directory):
    return (isinstance(directory,str) and re.fullmatch(r"Default|Profile [0-9]+",directory)
            and (CHROME/directory/"Preferences").is_file())


def profiles():
    return {k:v for k,v in mappings().items() if k.strip() and available(v)}


def discover_profiles(saved):
    # Chrome's metadata can be incomplete even when the file is readable.
    try:
        cache=json.loads((CHROME/"Local State").read_text(encoding="utf8"))["profile"]["info_cache"]
    except (OSError,ValueError,KeyError,TypeError):
        cache={}
    if not isinstance(cache,dict):
        cache={}
    candidates={"Default",*cache}
    candidates.update(d for d in saved.values() if isinstance(d,str))
    try:
        candidates.update(p.name for p in CHROME.iterdir())
    except OSError:
        pass  # Direct checks can still work when enumeration is restricted.
    choices={}
    for directory in sorted(candidates):
        if not available(directory):
            continue
        info=cache.get(directory)
        name=info.get("name") if isinstance(info,dict) else None
        choices[directory]=name if isinstance(name,str) and name.strip() else directory
    return choices


def manage(body):
    with PROFILE_LOCK:
        saved=mappings()
        choices=discover_profiles(saved)
        if body["action"]!="inspectProfiles":
            name=body["name"]
            if body["action"]=="addProfile":
                directory=body["directory"]
                if body.get("manual") is True:
                    if not available(directory):
                        raise ValueError("Verify the last folder in Chrome Profile Path.")
                elif directory not in choices or choices[directory]!=body["display"]:
                    raise ValueError("Chrome profiles changed. Refresh and check again.")
                if not re.fullmatch(r"[\w .&'-]{1,60}",name) or name!=" ".join(name.split()):
                    raise ValueError("Use a short business name with single spaces.")
                if name.casefold() in {key.casefold() for key in saved}:
                    raise ValueError("Business name already linked. Remove the old link first.")
                saved[name]=directory
            elif body["action"]=="removeProfile":
                if name not in saved or saved[name]!=body["directory"]:
                    raise ValueError("Link changed. Refresh before removing.")
                del saved[name]
            else:
                raise ValueError("Unknown profile action.")
            tmp=MAPPING.with_suffix("."+secrets.token_hex(8)+".tmp")
            try:
                with tmp.open("x",encoding="utf8") as f:
                    os.chmod(tmp,0o600)
                    json.dump(saved,f,ensure_ascii=False,indent=2)
                os.replace(tmp,MAPPING)
            finally:
                tmp.unlink(missing_ok=True)
        return dict(choices=choices,links=saved,profiles=list(profiles()),chromeRoot=str(CHROME))


def parse(command):
    text=" ".join(command.lower().split()).strip(" .!?")
    if not re.search(r"\bbooking(?:[. ]com)?\b",text) or not re.search(r"\b(harga|prices?|rates?|tarif|biaya)\b",text):
        return None
    if re.search(r"\b(reserve|cancel|pay|bayar|pesan|batalkan|modify|ubah)\b",text):
        raise ValueError("This command only checks rates. No reservation or payment is possible.")
    names=profiles()
    selected=""
    if re.search(r"\b(?:profiles?|profil)\b",text):
        target=re.search(r'\b(?:profile|profil)\s+(?:named |bernama )?["“]?(.+?)(?:["”]|[,;]|\s+(?:dan|and|untuk|to|then|on|buka|lalu|check|cek|open)\b|$)',text)
        matches=[n for n in names if target and n.casefold()==target[1].strip()]
        if len(matches)!=1:
            raise ValueError("Chrome profile not recognized. Choose a configured profile in Mac controls.")
        selected=matches[0]
    if not re.search(r'\bblue\s*karma(?: dijiwa)? seminyak\b',text):
        raise ValueError("Enter the property and dates in Booking.com guest rates under Mac controls.")
    try:
        dates=[date(int(y),MONTHS[m],int(d)) for d,m,y in re.findall(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)\s+(\d{4})\b',text)]
        if not dates:
            dates=[date.fromisoformat(x) for x in re.findall(r'\b\d{4}-\d{2}-\d{2}\b',text)]
        if not 1<=len(dates)<=2: raise ValueError()
        def number(pattern, default):
            m=re.search(r'\b(\d+)\s*(?:'+pattern+r')\b',text)
            return int(m[1]) if m else default
        if number('children|child|kids?|anak',0) or number('rooms?|kamar',1)!=1:
            raise ValueError()
        end=dates[1] if len(dates)==2 else dates[0]+timedelta(days=number('nights?|malam',1))
    except (KeyError,ValueError,OverflowError):
        raise ValueError("Check the stay dates and occupancy. Use 24 January 2027 or 2027-01-24. One room, adults only.")
    return dict(profile=selected,hotel=BLUE,arrival=str(dates[0]),departure=str(end),adults=number('adults?|dewasa|orang',2))


def profile_directory(name):
    if not isinstance(name,str):
        raise ValueError("Invalid Chrome profile.")
    directory=profiles().get(name)
    if name and not directory:
        raise ValueError("Unknown Chrome profile. No other profile was opened.")
    return directory


def plan(values):
    name=values.get("profile","")
    directory=profile_directory(name)
    hotel=values["hotel"].strip()
    adults=values["adults"]
    start=date.fromisoformat(values["arrival"])
    end=date.fromisoformat(values["departure"])
    if not 1< len(hotel)<=100 or type(adults)!=int or not 1<=adults<=8 or not 1<=(end-start).days<=30:
        raise ValueError("Check the property, adults (1–8) and length of stay (1–30 nights).")
    query=dict(checkin=str(start),checkout=str(end),group_adults=adults,group_children=0,no_rooms=1,selected_currency="IDR")
    if hotel.casefold()==BLUE.casefold():
        url=ORIGIN+"/hotel/id/blue-karma.en-gb.html?"+urlencode(query)+"#availability"
    else:
        url=ORIGIN+"/searchresults.en-gb.html?"+urlencode(dict(ss=hotel,**query))
    detail=(f"Chrome · {name or 'let Chrome choose'} · {hotel} · {start} → {end} · "
            f"{adults} adult(s), 0 children, 1 room · IDR. Open guest rates only on www.booking.com.")
    return dict(profile=name,directory=directory,url=url),detail


def launch_args(params):
    if params["directory"]:
        if profiles().get(params["profile"])!=params["directory"]:
            raise ValueError("Profile changed. Preview again.")
        return ["/usr/bin/open","-n","-b","com.google.Chrome","--args",
                "--profile-directory="+params["directory"],"--new-window",params["url"]]
    return ["/usr/bin/open","-b","com.google.Chrome",params["url"]]


def visible_prices(data):
    import subprocess
    result=subprocess.run(["/usr/bin/swift",str(Path(__file__).with_name("rate_ocr.swift"))],
                          input=data,capture_output=True,check=True,timeout=60)
    amounts=re.findall(r"(?i)\b(?:rp\.?|idr)\s*\d{1,3}(?:[., ]\d{3}){1,3}\b",result.stdout.decode())
    return list(dict.fromkeys(amounts))[:24]
