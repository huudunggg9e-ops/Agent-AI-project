"""Trạng thái live + sơ đồ DOT cho giao diện trực quan."""
import re
import time

from config.criteria import CRITERIA

COLORS = {"pending": "#e5e7eb", "running": "#fde68a", "done": "#a7f3d0"}


class LiveState:
    def __init__(self, paper_ids: list[str]):
        self.paper_ids = paper_ids
        self.nodes = {"A1": "pending", "A3": "pending", "A4": "pending",
                      **{f"A2:{p}": "pending" for p in paper_ids}}
        self.cells: dict[tuple[str, str], str] = {}   # (crit, paper|"SYN") -> text
        self.done = 0
        self.total = len(paper_ids) * len(CRITERIA) + len(CRITERIA)
        self.t0 = time.time()

    def apply(self, e: dict):
        if e["type"] == "stage":
            self.nodes[e["node"]] = e["state"]
        elif e["type"] == "result":
            mark = "" if e["verified"] or not e["has_quote"] else " ⚠"
            self.cells[(e["crit"], e["paper"])] = e["text"] + mark
            self.done += 1
        elif e["type"] == "synth":
            self.cells[(e["crit"], "SYN")] = e["text"]
            self.done += 1

    @property
    def progress(self) -> float:
        return min(1.0, self.done / self.total) if self.total else 0.0

    @property
    def elapsed(self) -> str:
        s = int(time.time() - self.t0)
        return f"{s // 60:02d}:{s % 60:02d}"

    def rows(self) -> list[dict]:
        out = []
        for i, c in enumerate(CRITERIA, 1):
            row = {"Tiêu chí": f"{i}. {c['label']}"}
            for p in self.paper_ids:
                row[p] = self.cells.get((c["id"], p), "⏳")
            row["Tổng hợp"] = self.cells.get((c["id"], "SYN"), "⏳")
            out.append(row)
        return out

    def dot(self) -> str:
        def node(name, label, key):
            st = self.nodes[key]
            pw = 3 if st == "running" else 1
            return f'{name} [label="{label}", fillcolor="{COLORS[st]}", penwidth={pw}];'
        ids = {p: f"P{i}" for i, p in enumerate(self.paper_ids)}
        L = ['digraph { rankdir=LR; node [shape=box, style="filled,rounded", fontname="Helvetica"];',
             node("A1", "Agent 1\\nParser & Chunking", "A1")]
        for p, n in ids.items():
            lab = re.sub(r'[^\w .\-]', "", p)[:24]
            L.append(node(n, f"Agent 2\\n{lab}", f"A2:{p}"))
            L.append(f"A1 -> {n}; {n} -> A3;")
        L += [node("A3", "Agent 3\\nSynthesizer (Reduce)", "A3"),
              node("A4", "Agent 4\\nMatrix & LaTeX", "A4"), "A3 -> A4; }"]
        return "\n".join(L)
