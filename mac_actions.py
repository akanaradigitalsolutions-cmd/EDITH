"""Small fixed action catalog. No free-form paths, URLs or shell commands."""
import hotel_lookup
import rate_workflow
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path

APPS = {
    "calculator": ("Calculator", "com.apple.calculator"),
    "obsidian": ("Obsidian", "md.obsidian"),
    "chrome": ("Chrome", "com.google.Chrome"),
}
SITES = {
    "booking": ("Booking.com extranet", "https://admin.booking.com/"),
    "agoda": ("Agoda YCS", "https://ycs.agoda.com/"),
    "meta": ("Meta Ads Manager", "https://adsmanager.facebook.com/"),
    "google": ("Google Ads", "https://ads.google.com/"),
    "analytics": ("Google Analytics", "https://analytics.google.com/"),
    "canva": ("Canva", "https://www.canva.com/"),
}
ALIASES = {
    "kalkulator": "calculator", "google chrome": "chrome",
    "booking": "booking", "booking.com": "booking", "booking com":"booking",
    "agoda":"agoda", "meta ads":"meta", "analytics":"analytics",
    "promotion demo":"demo", "promo demo":"demo","demo promosi":"demo"
}
OPTIONS = {key:item[0] for key,item in {**APPS,**SITES}.items()}
OPTIONS["rates"]="Booking.com guest rates"
OPTIONS["demo"]="Promotion demo"
ALIASES.update({name.lower():key for key,name in OPTIONS.items()})
pending = {}
lock = threading.Lock()
browser_lock = threading.Lock()


def rate_check(values):
    base, discount, floor = (values[k] for k in ("base","discount","floor"))
    if not all(type(n) is int for n in (base,discount,floor)) or not (
        1 <= base <= 1_000_000_000 and 1 <= floor <= 1_000_000_000 and 1 <= discount <= 99
    ):
        raise ValueError("Use whole rupiah amounts and a discount of 1–99%.")
    price = base * (100-discount) // 100
    return f"IDR {price:,} · " + ("Below minimum" if price < floor else "Meets minimum")


def preview(key, values):
    if key not in OPTIONS:
        raise ValueError("Unknown action")
    params = {}
    if key=="rates":
        params,detail=hotel_lookup.plan(values)
        params["stay"]={k:values[k] for k in ("hotel","adults","arrival","departure")}
        params["stay"]["profile"]=params["profile"]
        detail+=" Verify the page and total, then save a report separately."
    elif key == "demo":
        params = {k:values[k] for k in ("base","discount","floor")}
        rate_check(params)
        detail = (f"Local Chrome rehearsal · IDR {params['base']:,} less {params['discount']}% "
                  f"· minimum IDR {params['floor']:,}. No live site or submission.")
    elif key in SITES or key=="chrome":
        name=values.get("profile","")
        directory=hotel_lookup.profile_directory(name)
        url=SITES[key][1] if key in SITES else "chrome://newtab/"
        if name:
            params=dict(profile=name,directory=directory,url=url)
        detail=f"Chrome · {name or 'let Chrome choose'} · {url}. Verify the signed-in account."
    elif key in APPS:
        detail = "Launch or focus the Mac app " + APPS[key][0]
    with lock:
        now=time.monotonic()
        for ref in list(pending):
            if pending[ref][0]<=now:
                del pending[ref]
        if len(pending)>=40:
            raise ValueError("Too many pending actions. Wait two minutes.")
        ref=secrets.token_urlsafe(20)
        pending[ref]=(now+120,key,params)
    return dict(ref=ref,title=OPTIONS[key],detail=detail)


def launch(key,params):
    if sys.platform!='darwin':
        raise ValueError("This release supports Mac actions only.")
    if key=="demo":
        if not browser_lock.acquire(False):
            raise ValueError("A rehearsal is already running.")
        try:
            return rehearse(params)
        finally:
            browser_lock.release()
    args=["/usr/bin/open","-b"]
    if key=="rates" or params.get("directory"):
        args=hotel_lookup.launch_args(params)
    elif key in APPS:
        args.append(APPS[key][1])
    else:
        args.extend(["com.google.Chrome",SITES[key][1]])
    subprocess.run(args,check=True,timeout=12,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return "macOS accepted the launch request for "+OPTIONS[key]+". Check the opened window."


def rehearse(params,headless=False):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as driver:
        browser=driver.chromium.launch(channel="chrome",headless=headless,slow_mo=0 if headless else 170)
        try:
            page=browser.new_page(offline=True)
            page.set_default_timeout(4000)
            page.set_content(Path(__file__).with_name("practice.html").read_text(encoding="utf8"))
            for name,value in params.items():
                page.locator("#"+name).fill(str(value))
            page.get_by_role("button",name="Check rate").click()
            result=page.locator("output").inner_text()
            if result!=rate_check(params) or any(page.locator("#"+k).input_value()!=str(v) for k,v in params.items()):
                raise ValueError("Could not verify the form. No submission made.")
            if not headless:
                page.wait_for_timeout(2200)
            return "Verified in offline Chrome · "+result+" · nothing published."
        finally:
            browser.close()


def handle(body):
    action=body["action"]
    if action in ("inspectProfiles","addProfile","removeProfile"):
        if sys.platform!="darwin":
            raise ValueError("Profile manager requires Mac.")
        return hotel_lookup.manage(body)
    if action=="saveRate":
        return rate_workflow.report(body)
    if action=="catalog":
        return dict(browserKeys=[*SITES,"chrome","rates"],options=OPTIONS,aliases=ALIASES,profiles=list(hotel_lookup.profiles()))
    if action=="parseRate":
        return dict(params=hotel_lookup.parse(body["text"]))
    if action=="preview":
        return preview(body["key"],body.get("params",{}))
    if action not in ("cancel","run"):
        raise ValueError("Unknown request")
    with lock:
        record=pending.pop(body["ref"],None)
    if action=="cancel":
        return dict(message="Cancelled.")
    if not record or time.monotonic()>=record[0]:
        raise ValueError("Expired or already used. Preview again.")
    result=dict(message=launch(record[1],record[2]))
    if record[1]=="rates":
        result["workflow"]=rate_workflow.begin(record[2]["stay"])
    return result
