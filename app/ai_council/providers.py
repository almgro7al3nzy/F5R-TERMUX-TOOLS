from __future__ import annotations
import json, os, urllib.request, urllib.error
from dataclasses import dataclass
@dataclass
class AgentResult:
    provider:str; model:str; role:str; status:str; answer:str=""; error:str=""
class ProviderError(RuntimeError): pass
class OpenAICompatible:
    def __init__(self,name,key,url,model_env,default): self.name=name; self.key=key; self.url=url.rstrip("/"); self.model=os.getenv(model_env,default)
    def configured(self): return bool(os.getenv(self.key))
    def complete(self,prompt,system,timeout=45):
        key=os.getenv(self.key)
        if not key: raise ProviderError("API key is not configured")
        data=json.dumps({"model":self.model,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],"temperature":0.2}).encode()
        req=urllib.request.Request(self.url+"/chat/completions",data=data,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
        return _json(req,timeout)["choices"][0]["message"]["content"]
class Anthropic:
    name="anthropic"
    def __init__(self): self.model=os.getenv("F5R_ANTHROPIC_MODEL","claude-3-5-sonnet-latest")
    def configured(self): return bool(os.getenv("ANTHROPIC_API_KEY"))
    def complete(self,prompt,system,timeout=45):
        key=os.getenv("ANTHROPIC_API_KEY")
        if not key: raise ProviderError("API key is not configured")
        data=json.dumps({"model":self.model,"max_tokens":1800,"system":system,"messages":[{"role":"user","content":prompt}]}).encode()
        req=urllib.request.Request("https://api.anthropic.com/v1/messages",data=data,headers={"x-api-key":key,"anthropic-version":"2023-06-01","content-type":"application/json"})
        return _json(req,timeout)["content"][0]["text"]
class Gemini:
    name="gemini"
    def __init__(self): self.model=os.getenv("F5R_GEMINI_MODEL","gemini-2.0-flash")
    def configured(self): return bool(os.getenv("GEMINI_API_KEY"))
    def complete(self,prompt,system,timeout=45):
        key=os.getenv("GEMINI_API_KEY")
        if not key: raise ProviderError("API key is not configured")
        url="https://generativelanguage.googleapis.com/v1beta/models/"+self.model+":generateContent"
        data=json.dumps({"systemInstruction":{"parts":[{"text":system}]},"contents":[{"parts":[{"text":prompt}]}]}).encode()
        req=urllib.request.Request(url,data=data,headers={"content-type":"application/json","x-goog-api-key":key})
        return _json(req,timeout)["candidates"][0]["content"]["parts"][0]["text"]
def _json(req,timeout):
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r: return json.loads(r.read(4_000_000).decode("utf-8"))
    except urllib.error.HTTPError as e: raise ProviderError("Provider HTTP %s: %s"%(e.code,e.read(1200).decode("utf-8","replace"))) from e
    except (urllib.error.URLError,TimeoutError,ValueError,KeyError,IndexError) as e: raise ProviderError(str(e)) from e
def registry():
    return {"openai":OpenAICompatible("openai","OPENAI_API_KEY",os.getenv("F5R_OPENAI_BASE_URL","https://api.openai.com/v1"),"F5R_OPENAI_MODEL","gpt-4o-mini"),"deepseek":OpenAICompatible("deepseek","DEEPSEEK_API_KEY","https://api.deepseek.com/v1","F5R_DEEPSEEK_MODEL","deepseek-chat"),"openrouter":OpenAICompatible("openrouter","OPENROUTER_API_KEY","https://openrouter.ai/api/v1","F5R_OPENROUTER_MODEL","openai/gpt-4o-mini"),"anthropic":Anthropic(),"gemini":Gemini()}
def public_status(): return [{"id":"mock","configured":True,"model":"simulation"}]+[{"id":k,"configured":v.configured(),"model":v.model} for k,v in registry().items()]
