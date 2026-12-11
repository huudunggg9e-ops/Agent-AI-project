"""Agent 3 - Cross-Paper Synthesizer & Critic (Reduce phase), theo từng tiêu chí."""
from typing import Callable

from config.criteria import CRITERIA
from . import llm
from .schemas import PaperAnalysis, Synthesis

SYSTEM = (
    "Bạn là nhà phản biện khoa học. Dựa DUY NHẤT vào câu trả lời của từng bài được cung cấp, "
    "chỉ ra: (1) điểm giao thoa, (2) mâu thuẫn số liệu/quan điểm, (3) khoảng trống tri thức. "
    'Tiếng Việt, tối đa 100 từ, nêu rõ bài nào (theo mã bài). Trả JSON: {"synthesis": "..."}.'
)


def synthesize(analyses: list[PaperAnalysis], on_progress: Callable[[str], None] = lambda m: None,
               on_event: Callable[[dict], None] = lambda e: None) -> Synthesis:
    out = Synthesis()
    for crit in CRITERIA:
        on_progress(f"[Agent3] {crit['id']} {crit['label']}")
        body = "\n".join(
            f"- Bài {a.paper_id}: {a.answers[crit['id']].answer}"
            + ("" if a.answers[crit['id']].verified or not a.answers[crit['id']].quote else " (⚠ chưa xác thực trích dẫn)")
            for a in analyses)
        data = llm.chat_json(SYSTEM, f"CÂU HỎI TỔNG HỢP: {crit['cross_question']}\n\n{body}")
        out.answers[crit["id"]] = str(data.get("synthesis", ""))
        on_event({"type": "synth", "crit": crit["id"], "text": out.answers[crit["id"]]})
    return out
