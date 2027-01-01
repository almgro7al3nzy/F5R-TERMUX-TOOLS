from __future__ import annotations
import asyncio,time
from .providers import AgentResult,registry
class Council:
    def __init__(self,timeout=45,max_agents=4): self.timeout=timeout; self.max_agents=max_agents
    async def run(self,question,providers,mode="mock",cross_review=False):
        question=question.strip()
        if not question: raise ValueError("اكتب السؤال أولاً")
        if len(question)>20000: raise ValueError("الحد الأقصى 20000 حرف")
        if not providers: providers=["mock"]
        if len(providers)>self.max_agents: raise ValueError("الحد الأقصى أربعة وكلاء في الجولة")
        started=time.monotonic()
        if mode=="mock": results=await asyncio.gather(*(asyncio.to_thread(self._mock,p,question) for p in providers))
        elif mode=="live": results=await asyncio.gather(*(self._live(p,question) for p in providers))
        else: raise ValueError("وضع التشغيل غير صالح")
        good=[r for r in results if r.status=="success"]
        if cross_review and mode=="live" and len(good)>1:
            reviews=await asyncio.gather(*(self._review(r,good,question) for r in good))
            for r,review in zip(good,reviews):
                if review: r.answer += "\\n\\nمراجعة نقدية متبادلة:\\n"+review
        return {"question":question,"mode":mode,"duration_ms":round((time.monotonic()-started)*1000),"agents":[r.__dict__ for r in results],"synthesis":self._synthesize(results),"scorecard":{"agents_total":len(results),"agents_success":len(good),"agents_failed":len(results)-len(good),"coverage_percent":round(100*len(good)/len(results)),"evidence_warning":"هذه النسبة تقيس نجاح الاستدعاءات فقط ولا تضمن صحة المحتوى."}}
    def _mock(self,name,q): return AgentResult(name,"simulation","محاكاة","success","[محاكاة محلية] استلم الوكيل: "+q[:400]+"\\nهذه ليست إجابة من نموذج ذكاء اصطناعي خارجي.")
    async def _live(self,name,q):
        p=registry().get(name)
        if not p: return AgentResult(name,"-","وكيل","error",error="مزود غير معروف")
        if not p.configured(): return AgentResult(name,p.model,"وكيل","error",error="مفتاح API غير مضبوط")
        try:
            ans=await asyncio.wait_for(asyncio.to_thread(p.complete,"حلل الطلب وقدّم إجابة مستقلة منظمة مع الافتراضات والقيود: "+q,"أنت خبير ضمن مجلس مستقل. لا تختلق حقائق أو مصادر وصرح بعدم اليقين.",self.timeout),self.timeout+3)
            return AgentResult(name,p.model,"خبير مستقل","success",str(ans)[:14000])
        except Exception as e: return AgentResult(name,p.model,"خبير مستقل","error",error=str(e)[:500])
    async def _review(self,own,all_results,q):
        peers="\\n".join(x.provider+": "+x.answer[:1800] for x in all_results if x.provider!=own.provider)
        try: return await asyncio.wait_for(asyncio.to_thread(registry()[own.provider].complete,"راجع هذه الإجابات نقدياً عن السؤال "+q+"\\n"+peers,"أنت مراجع مستقل؛ اذكر التصحيحات الجوهرية فقط." ,self.timeout),self.timeout+3)
        except Exception as e: return "تعذرت المراجعة: "+str(e)[:160]
    def _synthesize(self,results):
        good=[r for r in results if r.status=="success"]
        if not good: return "لم تصل إجابة ناجحة. تحقق من مفاتيح API أو استخدم المحاكاة."
        if all(r.model=="simulation" for r in good): return "اكتملت المحاكاة دون اتصال أو تكلفة. هذه ليست إجابة معرفية حقيقية؛ اختر الوضع المباشر بعد إعداد مفاتيحك للحصول على نتائج فعلية."
        out=["الخلاصة الأولية: لا تعتبر اتفاق الوكلاء دليلاً كافياً. تحقق من المصادر والافتراضات.","","مخرجات الوكلاء:"]
        for r in good: out.append("\\n--- "+r.provider+" ---\\n"+r.answer[:1800])
        out.append("\\nالتوصية: اعتمد النتيجة المدعومة بأدلة قابلة للتحقق، واطلب توضيحاً عند التعارض.")
        return "\\n".join(out)
