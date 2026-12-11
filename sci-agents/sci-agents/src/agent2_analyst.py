"""Agent 2 - Single-Paper Analyst (Map phase): mỗi tiêu chí = 1 lượt gọi LLM nhỏ."""
import re
from typing import Callable

from config.criteria import CRITERIA
from . import llm
from .schemas import Answer, Paper, PaperAnalysis

MAX_CONTEXT_CHARS = 12000
SYSTEM = (
    "Bạn là chuyên viên phân tích tài liệu khoa học. CHỈ dùng các đoạn văn được cung cấp, "
    "không dùng kiến thức ngoài. Trả về JSON đúng dạng: "
    '{"answer": "...", "quote": "trích NGUYÊN VĂN <=30 từ làm bằng chứng", "location": "id đoạn, vd method#2"}. '
    'Nếu không có thông tin, đặt answer="Không đề cập", quote="" và location="".'
)


def _norm(s: str) -> str:
    return re.sub(r"\W+", " ", s.lower()).strip()


def select_chunks(paper: Paper, sections: list[str]):
    picked = [c for s in sections for c in paper.chunks if c.section == s]
    if not picked:
        picked = [c for c in paper.chunks if c.section != "references"]
    out, total = [], 0
    for c in picked:
        if total + len(c.text) > MAX_CONTEXT_CHARS:
            break
        out.append(c); total += len(c.text)
    return out


def analyze_paper(paper: Paper, on_progress: Callable[[str], None] = lambda m: None,
                  on_event: Callable[[dict], None] = lambda e: None) -> PaperAnalysis:
    result = PaperAnalysis(paper_id=paper.paper_id, title=paper.title)
    for crit in CRITERIA:
        on_progress(f"[Agent2] {paper.paper_id} · {crit['id']} {crit['label']}")
        chunks = select_chunks(paper, crit["sections"])
        ctx = "\n\n".join(f"[{c.id}] {c.text}" for c in chunks)
        data = llm.chat_json(SYSTEM, f"CÂU HỎI: {crit['question']}\n\nVĂN BẢN:\n{ctx}")
        ans = Answer(answer=str(data.get("answer", "Không đề cập")),
                     quote=str(data.get("quote", "")), location=str(data.get("location", "")))
        if ans.quote:  # chống bịa: quote phải nằm trong văn bản nguồn
            ans.verified = _norm(ans.quote) in _norm(ctx)
        result.answers[crit["id"]] = ans
        on_event({"type": "result", "paper": paper.paper_id, "crit": crit["id"],
                  "text": ans.answer, "verified": ans.verified, "has_quote": bool(ans.quote)})
    return result
