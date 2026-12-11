"""Agent 4 - Matrix & LaTeX Formatter (không cần LLM: xuất xác định, tránh lỗi biên dịch)."""
from config.criteria import CRITERIA
from .schemas import PaperAnalysis, Synthesis

N_PAPER_COLS = 3  # 5 cột = Tiêu chí + 3 bài + Tổng hợp (chỉnh nếu khung của bạn khác)

_LATEX_MAP = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
              "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def escape_latex(s: str) -> str:
    return "".join(_LATEX_MAP.get(ch, ch) for ch in s.replace("\r", "")).replace("\n", " ")


def _cell(a: PaperAnalysis, cid: str) -> str:
    x = a.answers[cid]
    loc = f" ({x.location})" if x.location else ""
    return x.answer + loc


def build_rows(analyses: list[PaperAnalysis], syn: Synthesis) -> tuple[list[str], list[list[str]]]:
    papers = analyses[:N_PAPER_COLS]
    header = ["Tiêu chí phân tích"] + [p.paper_id for p in papers] + [""] * (N_PAPER_COLS - len(papers)) + ["Tổng hợp điểm giao thoa và khoảng trống"]
    rows = []
    for c in CRITERIA:
        cells = [f"{c['id'][1:].lstrip('0')}. {c['label']}"] + [_cell(p, c["id"]) for p in papers]
        cells += [""] * (N_PAPER_COLS - len(papers)) + [syn.answers.get(c["id"], "")]
        rows.append(cells)
    return header, rows


def to_markdown(analyses, syn) -> str:
    h, rows = build_rows(analyses, syn)
    esc = lambda s: s.replace("|", "\\|").replace("\n", "<br>")
    lines = ["| " + " | ".join(esc(x) for x in h) + " |", "|" + "---|" * len(h)]
    lines += ["| " + " | ".join(esc(x) for x in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def to_latex(analyses, syn) -> str:
    papers = analyses[:N_PAPER_COLS]
    heads = []
    for k in range(N_PAPER_COLS):
        who = escape_latex(papers[k].paper_id) if k < len(papers) else "Tác giả, Năm"
        heads.append(rf"\textbf{{Bài báo {k+1}}} \newline ({who})")
    rows = []
    for idx, c in enumerate(CRITERIA, 1):
        cells = [escape_latex(f"{idx}. {c['label']}")]
        cells += [escape_latex(_cell(p, c["id"])) for p in papers] + [""] * (N_PAPER_COLS - len(papers))
        cells.append(escape_latex(syn.answers.get(c["id"], "")))
        rows.append(" & ".join(cells) + r" \\" + "\n        \\addlinespace[4pt]")
    body = "\n        ".join(rows)
    return rf"""\documentclass[12pt,a4paper]{{article}}
\usepackage[utf8]{{inputenc}}
\usepackage[T5]{{fontenc}}
\usepackage[vietnamese]{{babel}}
\usepackage[margin=1.5cm, landscape]{{geometry}}
\usepackage{{tabularx}}
\usepackage{{booktabs}}
\usepackage{{array}}
\usepackage{{ragged2e}}
\newcolumntype{{L}}{{>{{\RaggedRight\arraybackslash}}X}}

\begin{{document}}

\begin{{table}}[htbp]
    \centering
    \caption{{Ma trận tổng hợp và đối chiếu tài liệu nghiên cứu theo 11 tiêu chí cốt lõi}}
    \label{{tab:literature_matrix}}
    \renewcommand{{\arraystretch}}{{1.4}}
    \footnotesize
    \begin{{tabularx}}{{\textwidth}}{{@{{}} p{{4.2cm}} L L L L @{{}}}}
        \toprule
        \textbf{{Tiêu chí phân tích}} &
        {heads[0]} &
        {heads[1]} &
        {heads[2]} &
        \textbf{{Tổng hợp điểm giao thoa và khoảng trống}} \\
        \midrule
        {body}
        \bottomrule
    \end{{tabularx}}
\end{{table}}

\end{{document}}
"""
