"""Opt-in, one-question OpenAI Responses API client. No vault or tool access."""
import http.client
import os
import json
import threading

_KEY=os.environ.pop("EDITH_OPENAI_API_KEY","").strip()
LOCK=threading.Lock()
MODEL="gpt-6.3-astra"


def configured():
    return bool(_KEY)


def ask(body):
    question=body.get("question")
    if body.get("confirmed") is not True or not isinstance(question,str) or not 1<=len(question.strip())<=1600:
        raise ValueError("Review and confirm a question of up to 1,600 characters.")
    if not configured():
        raise ValueError("Astra is off. Start the optional API session first.")
    if not LOCK.acquire(blocking=False):
        raise ValueError("An Astra request is already running.")
    conn=http.client.HTTPSConnection("api.openai.com",timeout=90)
    try:
        payload=dict(model=MODEL,input=question,store=False,max_output_tokens=1200)
        headers={"Content-Type":"application/json","Authorization":"Bearer "+_KEY}
        conn.request("POST","/v1/responses",json.dumps(payload),headers)
        res=conn.getresponse()
        if res.status!=200:
            raise ValueError(f"OpenAI returned HTTP {res.status}. Check API access, funds and limits.")
        data=json.loads(res.read(2000000))
        reply="\n".join(c["text"] for item in data["output"] if item.get("type")=="message"
                        for c in item["content"] if c.get("type")=="output_text")
        if not reply.strip() or data.get("status")!="completed":
            raise ValueError("No complete reply within the output limit. Usage may be billed.")
        usage=data.get("usage") or {}
        return dict(answer=reply,tokens=usage.get("total_tokens"))
    except (OSError,http.client.HTTPException,KeyError,TypeError,AttributeError,json.JSONDecodeError,UnicodeError):
        raise ValueError("Could not confirm a reply. Check usage before retrying.") from None
    finally:
        LOCK.release()
        conn.close()
