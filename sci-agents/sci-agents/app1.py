"""Streamlit UI: streamlit run app.py"""
import tempfile
from pathlib import Path

import streamlit as st

from src import pipeline

st.set_page_config(page_title="Sci Multi-Agent", layout="wide")
st.title("Multi-Agent đối chiếu tài liệu khoa học")

FLOW = '''digraph { rankdir=LR; node [shape=box, style=filled, fillcolor="%s"];
 A1 [label="Agent 1\\nParser"]; A2 [label="Agent 2\\nAnalyst (map)"];
 A3 [label="Agent 3\\nSynthesizer (reduce)"]; A4 [label="Agent 4\\nFormatter"];
 A1 -> A2 -> A3 -> A4 }'''

files = st.file_uploader("Tải bài báo", type=["pdf", "docx", "tex", "txt"], accept_multiple_files=True)
if st.button("Chạy", disabled=not files):
    tmp = Path(tempfile.mkdtemp())
    paths = []
    for f in files:
        p = tmp / f.name; p.write_bytes(f.getvalue()); paths.append(str(p))
    graph, log, box = st.empty(), [], st.empty()
    graph.graphviz_chart(FLOW % "#dddddd")

    def progress(msg):
        log.append(msg); box.code("\n".join(log[-15:]))

    res = pipeline.run(paths, "output", progress)
    graph.graphviz_chart(FLOW % "#b7e4c7")
    st.markdown(res["markdown"])
    c1, c2 = st.columns(2)
    c1.download_button("Tải matrix.md", res["markdown"], "matrix.md")
    c2.download_button("Tải matrix.tex", res["latex"], "matrix.tex")
