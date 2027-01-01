from __future__ import annotations
import asyncio, time
from .providers import AgentResult, registry
ROLES = [
    ("analyst", "حلل المشكلة وحدد الوقائع والافتراضات والأسئلة الناقصة."),
    ("expert", "قدم حلاً خبيراً عملياً مع خطوات التنفيذ والقيود."),
    ("critic", "اختبر الحل وابحث عن الأخطاء والثغرات والبدائل والمخاطر."),
    ("verifier", "راجع الاتساق وافصل الحقائق عن الاستنتاجات وما يحتاج إلى مصدر.")
]
class Council:
    def __init__(self, timeout=45, max_agents=4): self.timeout=timeout; self.max_agents=max_agents
    async def run(self, question, providers, mode="mock", cross_review=False):
        question=question.strip()
        if not question: raise ValueError("اكتب السؤال أولاً")
        if len(question)>20000: raise ValueError("الحد الأقصى 20000 حرف")
        if not providers: providers=["mock"]
        if len(providers)>self.max_agents: raise ValueError("الحد الأقصى أربعة وكلاء في الجولة")
        if len(set(providers)) != len(providers): raise ValueError("لا تكرر المزود نفسه في الجولة")
        started=time.monotonic()
        tasks=[]
        for i, provider in enumerate(providers):
            role, instruction=ROLES[i % len(ROLES)]
            tasks.append((lambda p=provider, q=question, r=role, i=instruction: self._mock(p, q, r, i)) if mode=="mock" else self._live(provider, question, role, instruction) if mode=="live" else None)
        if any(task is None for task in tasks): raise ValueError("وضع التشغيل غير صالح")
        results=await asyncio.gather(*(asyncio.to_thread(task) if mode=="mock" else task for task in tasks))
        good=[r for r in results if r.status=="success"]
        if cross_review and mode=="live" and len(good)>1:
            reviews=await asyncio.gather(*(self._review(r,good,question) for r in good))
            for result, review in zip(good,reviews):
                if review: result.answer += chr(10)*2 + "مراجعة نقدية متبادلة:" + chr(10) + review
        return {"question":question,"mode":mode,"duration_ms":round((time.monotonic()-started)*1000),"agents":[r.__dict__ for r in results],"synthesis":self._synthesize(results),"scorecard":{"agents_total":len(results),"agents_success":len(good),"agents_failed":len(results)-len(good),"coverage_percent":round(100*len(good)/len(results)),"evidence_warning":"هذه النسبة تقيس نجاح الاستدعاءات فقط ولا تضمن صحة المحتوى."}}
    def _mock(self, name, question, role, instruction):
        return AgentResult(name,"simulation",role,"success","[محاكاة محلية] الدور: "+role+". "+instruction+chr(10)+"استلم الوكيل: "+question[:400]+chr(10)+"هذه ليست إجابة من نموذج ذكاء اصطناعي خارجي.")
    async def _live(self, name, question, role, instruction):
        provider=registry().get(name)
        if not provider: return AgentResult(name,"-",role,"error",error="مزود غير معروف")
        if not provider.configured(): return AgentResult(name,provider.model,role,"error",error="مفتاح API غير مضبوط")
        try:
            system="أنت عضو في مجلس خبراء مستقل. دورك: "+role+". "+instruction+" لا تختلق حقائق أو مصادر وصرح بعدم اليقين."
            answer=await asyncio.wait_for(asyncio.to_thread(provider.complete,"حلل الطلب التالي: "+question,system,self.timeout),self.timeout+3)
            return AgentResult(name,provider.model,role,"success",str(answer)[:14000])
        except Exception as exc: return AgentResult(name,provider.model,role,"error",error=str(exc)[:500])
    async def _review(self, own, all_results, question):
        peers=chr(10).join(x.provider+": "+x.answer[:1800] for x in all_results if x.provider!=own.provider)
        try:
            return await asyncio.wait_for(asyncio.to_thread(registry()[own.provider].complete,"راجع الإجابات التالية نقدياً عن السؤال: "+question+chr(10)+peers,"أنت مراجع مستقل؛ اذكر التصحيحات الجوهرية فقط ولا توافق لمجرد المجاملة.",self.timeout),self.timeout+3)
        except Exception as exc: return "تعذرت المراجعة: "+str(exc)[:160]
    def _synthesize(self, results):
        good=[r for r in results if r.status=="success"]
        if not good: return "لم تصل إجابة ناجحة. تحقق من مفاتيح API أو استخدم المحاكاة."
        if all(r.model=="simulation" for r in good): return "اكتملت المحاكاة دون اتصال أو تكلفة. هذه ليست إجابة معرفية حقيقية؛ اختر الوضع المباشر بعد إعداد مفاتيحك للحصول على نتائج فعلية."
        out=["الخلاصة الأولية: لا تعتبر اتفاق الوكلاء دليلاً كافياً. تحقق من المصادر والافتراضات.","","مخرجات الوكلاء:"]
        for result in good: out.extend(["", "--- "+result.provider+" / "+result.role+" ---", result.answer[:1800]])
        out.extend(["", "التوصية: اعتمد النتيجة المدعومة بأدلة قابلة للتحقق، واطلب توضيحاً عند التعارض."])
        return chr(10).join(out)
