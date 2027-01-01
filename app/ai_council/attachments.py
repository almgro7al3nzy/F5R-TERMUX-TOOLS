import base64, io, json, zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree
MAX_BYTES=5*1024*1024
MAX_TEXT=60000
ALLOWED={".txt",".md",".csv",".json",".pdf",".docx"}
def extract_attachment(item):
    if item is None:return ""
    if not isinstance(item,dict): raise ValueError("Invalid attachment")
    name=item.get("name"); encoded=item.get("data")
    if not isinstance(name,str) or not isinstance(encoded,str): raise ValueError("Invalid attachment metadata")
    suffix=PurePosixPath(name.replace("\\\\","/")).suffix.lower()
    if suffix not in ALLOWED: raise ValueError("نوع الملف غير مدعوم. الأنواع: TXT, MD, CSV, JSON, PDF, DOCX")
    try: raw=base64.b64decode(encoded,validate=True)
    except Exception as e: raise ValueError("بيانات الملف غير صالحة") from e
    if not raw or len(raw)>MAX_BYTES: raise ValueError("حجم الملف يجب ألا يتجاوز 5MB")
    if suffix in {".txt",".md",".csv",".json"}:
        text=raw.decode("utf-8-sig")
        if suffix==".json":
            try: text=json.dumps(json.loads(text),ensure_ascii=False,indent=2)
            except json.JSONDecodeError as e: raise ValueError("ملف JSON غير صالح") from e
    elif suffix==".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                xml=z.read("word/document.xml")
            root=ElementTree.fromstring(xml)
            text="\\n".join("".join(t.itertext()) for t in root.iter() if t.tag.endswith("}p"))
        except Exception as e: raise ValueError("تعذر قراءة ملف DOCX") from e
    else:
        try:
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(raw))
            if reader.is_encrypted: raise ValueError("ملف PDF مشفر؛ أزل الحماية قبل رفعه")
            text="\\n".join((page.extract_text() or "") for page in reader.pages[:80])
        except ImportError as e: raise ValueError("قراءة PDF تتطلب تثبيت pypdf: pip install pypdf") from e
        except ValueError: raise
        except Exception as e: raise ValueError("تعذر استخراج النص من PDF") from e
    text=text.strip()
    if not text: raise ValueError("لم يتم العثور على نص قابل للاستخراج في الملف")
    return "\\n\\n[محتوى الملف: "+name[:160]+"]\\n"+text[:MAX_TEXT]
