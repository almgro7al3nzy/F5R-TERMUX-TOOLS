import asyncio
from .orchestrator import Council
from .providers import public_status
from .storage import CouncilStore
from .attachments import extract_attachment
class CouncilRoutes:
    def __init__(self,settings): self.store=CouncilStore(settings.data_dir/"ai_council.sqlite3"); self.council=Council()
    def get(self,h,path):
        if path=="/api/council/providers": h.send_json({"providers":public_status(),"modes":["mock","live"]}); return True
        if path=="/api/council/sessions": h.send_json({"sessions":self.store.list()}); return True
        if path.startswith("/api/council/sessions/"):
            d=self.store.get(path.rsplit("/",1)[-1]); h.send_json(d or {"error":"Not found"},200 if d else 404); return True
        if path in ("/council","/council/","/council/index.html"): h.static_file("council.html","text/html"); return True
        if path=="/council.js": h.static_file("council.js","text/javascript"); return True
        if path=="/council.css": h.static_file("council.css","text/css"); return True
        return False
    def post(self,h,path,payload):
        if path!="/api/council/run": return False
        try:
            if not isinstance(payload,dict): raise ValueError("Invalid payload")
            q=payload.get("question",""); ps=payload.get("providers",["mock"]); sid=payload.get("session_id")
            if not isinstance(q,str) or not isinstance(ps,list) or any(not isinstance(x,str) for x in ps): raise ValueError("Invalid question or provider list")
            document=extract_attachment(payload.get("attachment"))
            if document: q=(q+chr(10)*2+document).strip()
            context=""
            if sid:
                if not isinstance(sid,str): raise ValueError("Invalid session id")
                prior=self.store.get(sid)
                if not prior: raise ValueError("Session not found")
                history=prior["messages"][-8:]
                context=chr(10)*2+"سياق المحادثة السابقة (للاستمرارية فقط):"+chr(10)+chr(10).join(m["role"]+": "+m["content"][:2500] for m in history)
            result=asyncio.run(self.council.run((context+chr(10)*2+q) if context else q,ps,payload.get("mode","mock"),bool(payload.get("cross_review",False))))
            result["session_id"]=self.store.append(sid,q,result) if sid else self.store.save(q,result)
            h.send_json(result)
        except ValueError as e: h.send_json({"error":str(e)},400)
        except Exception: h.send_json({"error":"Council processing failed"},500)
        return True
