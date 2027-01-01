"""Read-only social metrics analysis; no platform automation or network access."""
from __future__ import annotations
import csv
import io
from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class PostSnapshot:
    post_id: str
    captured_at: str
    views: int
    likes: int
    comments: int
    shares: int = 0

    def __post_init__(self):
        if not self.post_id.strip(): raise ValueError("post_id is required")
        if not self.captured_at.strip(): raise ValueError("captured_at is required")
        for name in ("views", "likes", "comments", "shares"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.likes + self.comments + self.shares > 10**15:
            raise ValueError("engagement counters are outside the supported range")

def engagement_rate(snapshot: PostSnapshot) -> float | None:
    if snapshot.views == 0: return None
    return round((snapshot.likes + snapshot.comments + snapshot.shares) / snapshot.views * 100, 2)

def compare_snapshots(snapshots: Iterable[PostSnapshot]) -> list[dict]:
    grouped: dict[str, list[PostSnapshot]] = {}
    for item in snapshots: grouped.setdefault(item.post_id, []).append(item)
    results=[]
    for post_id, rows in sorted(grouped.items()):
        rows.sort(key=lambda x: x.captured_at)
        first,last=rows[0],rows[-1]
        delta=last.views-first.views
        results.append({"post_id":post_id,"snapshots":len(rows),"latest":last.captured_at,
            "views":last.views,"likes":last.likes,"comments":last.comments,"shares":last.shares,
            "engagement_rate_percent":engagement_rate(last),"views_delta":delta,
            "views_change_percent":round(delta/first.views*100,2) if first.views else None})
    return results

def import_csv(content: str) -> list[PostSnapshot]:
    if not isinstance(content,str) or len(content.encode("utf-8")) > 2*1024*1024:
        raise ValueError("CSV must be text no larger than 2MB")
    reader=csv.DictReader(io.StringIO(content))
    required={"post_id","captured_at","views","likes","comments"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError("CSV requires columns: post_id,captured_at,views,likes,comments; shares is optional")
    rows=[]
    for line,row in enumerate(reader,start=2):
        try:
            values={key:int((row.get(key) or "0").strip()) for key in ("views","likes","comments","shares")}
            rows.append(PostSnapshot((row.get("post_id") or "").strip(),(row.get("captured_at") or "").strip(),**values))
        except (ValueError,TypeError) as exc:
            raise ValueError(f"Invalid CSV row {line}: {exc}") from exc
    return rows
