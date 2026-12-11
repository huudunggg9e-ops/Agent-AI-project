"""Orchestrator: Agent1 -> Agent2 (map) -> Agent3 (reduce) -> Agent4."""
import argparse
from pathlib import Path
from typing import Callable

from .agent1_parser import parse_document
from .agent2_analyst import analyze_paper
from .agent3_synthesizer import synthesize
from .agent4_formatter import to_latex, to_markdown


def run(files: list[str], outdir: str = "output", on_progress: Callable[[str], None] = print,
        on_event: Callable[[dict], None] = lambda e: None) -> dict:
    out = Path(outdir); out.mkdir(exist_ok=True)
    stage = lambda node, state: on_event({"type": "stage", "node": node, "state": state})

    stage("A1", "running")
    papers = []
    for f in files:
        on_progress(f"[Agent1] Đọc {f}")
        papers.append(parse_document(f))
    stage("A1", "done")

    analyses = []
    for p in papers:
        stage(f"A2:{p.paper_id}", "running")
        a = analyze_paper(p, on_progress, on_event)
        (out / f"{p.paper_id}.json").write_text(a.model_dump_json(indent=2), encoding="utf-8")
        analyses.append(a)
        stage(f"A2:{p.paper_id}", "done")

    stage("A3", "running")
    syn = synthesize(analyses, on_progress, on_event)
    stage("A3", "done")

    stage("A4", "running")
    on_progress("[Agent4] Xuất ma trận")
    md, tex = to_markdown(analyses, syn), to_latex(analyses, syn)
    (out / "matrix.md").write_text(md, encoding="utf-8")
    (out / "matrix.tex").write_text(tex, encoding="utf-8")
    stage("A4", "done")
    return {"markdown": md, "latex": tex, "analyses": analyses, "synthesis": syn}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--outdir", default="output")
    a = ap.parse_args()
    run(a.files, a.outdir)
