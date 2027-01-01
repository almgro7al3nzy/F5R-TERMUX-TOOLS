import base64, io, json, zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree
MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 60000
ALLOWED = {".txt", ".md", ".csv", ".json", ".pdf", ".docx"}
def extract_attachment(item):
    if item is None: return ""
    if not isinstance(item, dict): raise ValueError("Invalid attachment")
    name, encoded = item.get("name"), item.get("data")
    if not isinstance(name, str) or not isinstance(encoded, str): raise ValueError("Invalid attachment metadata")
    suffix = PurePosixPath(name.replace(chr(92), "/")).suffix.lower()
    if suffix not in ALLOWED: raise ValueError("نوع الملف غير مدعوم. الأنواع: TXT, MD, CSV, JSON, PDF, DOCX")
    try: raw = base64.b64decode(encoded, validate=True)
    except Exception as exc: raise ValueError("بيانات الملف غير صالحة") from exc
    if not raw or len(raw) > MAX_BYTES: raise ValueError("حجم الملف يجب ألا يتجاوز 5MB")
    if suffix in {".txt", ".md", ".csv", ".json"}:
        text = raw.decode("utf-8-sig")
        if suffix == ".json":
            try: text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
            except json.JSONDecodeError as exc: raise ValueError("ملف JSON غير صالح") from exc
    elif suffix == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive: xml = archive.read("word/document.xml")
            root = ElementTree.fromstring(xml)
            text = chr(10).join("".join(node.itertext()) for node in root.iter() if node.tag.endswith("}p"))
        except Exception as exc: raise ValueError("تعذر قراءة ملف DOCX") from exc
    else:
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted: raise ValueError("ملف PDF مشفر؛ أزل الحماية قبل رفعه")
            text = chr(10).join((page.extract_text() or "") for page in reader.pages[:80])
        except ImportError as exc: raise ValueError("قراءة PDF تتطلب تثبيت pypdf: pip install pypdf") from exc
        except ValueError: raise
        except Exception as exc: raise ValueError("تعذر استخراج النص من PDF") from exc
    text = text.strip()
    if not text: raise ValueError("لم يتم العثور على نص قابل للاستخراج في الملف")
    return chr(10) * 2 + "[محتوى الملف: " + name[:160] + "]" + chr(10) + text[:MAX_TEXT]
