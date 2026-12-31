"""Session-only handoff from an approved guest search to a user-checked report."""
import secrets
import threading
import time
from datetime import date
import brain

_lock=threading.Lock()
_sessions={}


def begin(stay):
    with _lock:
        now=time.monotonic()
        for token in list(_sessions):
            if _sessions[token][0]<=now:
                del _sessions[token]
        if len(_sessions)>=30:
            del _sessions[next(iter(_sessions))]
        token=secrets.token_urlsafe(24)
        _sessions[token]=(now+3600,stay.copy())
        return dict(token=token,stay=stay.copy())


def render(stay,body):
    price=body.get("total")
    if body.get("checked") is not True or type(price)!=int or not 1<=price<=10**12:
        raise ValueError("Confirm the stay and enter a whole IDR total.")
    room=body.get("room")
    tax=body.get("tax")
    if not isinstance(room,str) or not room.strip() or len(room)>140 or not room.isprintable():
        raise ValueError("Enter the room and rate plan on one line.")
    if tax not in ("included","excluded","unclear"):
        raise ValueError("Check the tax basis.")
    nights=(date.fromisoformat(stay['departure'])-date.fromisoformat(stay['arrival'])).days
    return (f"# Rate check · {stay['hotel']} · {stay['arrival']}\n\n"
            f"Recorded {brain.stamp()}\n\nBooking.com guest page · manually checked by operator\n\n"
            f"- Requested profile — {stay['profile'] or 'Chrome default'}\n"
            f"- Stay — {stay['arrival']} to {stay['departure']} ({nights} nights)\n"
            f"- Occupancy — {stay['adults']} adults, 1 room, no children\n"
            f"- Room and terms — {room.strip()}\n"
            f"- Stay total — IDR {price:,} · taxes {tax}\n"
            f"- Average per night — IDR {price/nights:,.0f} (rounded)\n\n"
            "Snapshot only. No reservation or rate change made by EDITH.")


def report(body):
    with _lock:
        token=body.get("token")
        record=_sessions.get(token)
        if not record or record[0]<=time.monotonic():
            raise ValueError("Report expired or already saved. Start a new rate check.")
        text=render(record[1],body)
        with brain.LOCK:
            brain.save("Reports",text)
        del _sessions[token]
        return dict(message="Saved in EDITH Brain → Reports.",report=text)
