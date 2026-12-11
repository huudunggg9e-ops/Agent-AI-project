"""Giao diện live: streamlit run app.py"""
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src import llm, pipeline
from src.viz import LiveState

st.set_page_config(page_title="Sci Multi-Agent - Live", layout="wide")
st.title("Multi-Agent đối chiếu tài liệu khoa học · Live Workflow")

with st.sidebar:
    demo = st.checkbox("Chạy thử (giả lập, không dùng model)", value=False)
    st.caption("Vàng = đang chạy · Xanh = xong · Xám = chờ · ⚠ = trích dẫn chưa xác thực")

files = st.file_uploader("Tải bài báo (nên 2-3 bài)", type=["pdf", "docx", "tex", "txt"],
                         accept_multiple_files=True)

if st.button("▶ Chạy", disabled=not files):
    llm.MOCK = demo
    tmp = Path(tempfile.mkdtemp())
    paths = []
    for f in files:
        p = tmp / f.name
        p.write_bytes(f.getvalue())
        paths.append(str(p))
    state = LiveState([Path(p).stem for p in paths])

    bar = st.progress(0.0, text="Bắt đầu...")
    graph = st.empty()
    st.subheader("Ma trận (điền theo thời gian thực)")
    table = st.empty()
    st.subheader("Nhật ký")
    logbox = st.empty()
    log: list[str] = []

    def render():
        bar.progress(state.progress, text=f"{state.done}/{state.total} bước · {state.elapsed}")
        graph.graphviz_chart(state.dot(), use_container_width=True)
        table.dataframe(pd.DataFrame(state.rows()), use_container_width=True, hide_index=True)

    def on_event(e):
        state.apply(e)
        render()

    def on_progress(m):
        log.append(m)
        logbox.code("\n".join(log[-12:]))

    render()
    try:
        res = pipeline.run(paths, "output", on_progress, on_event)
    except Exception as ex:  # hiển thị lỗi thay vì treo
        st.error(f"Lỗi: {ex}")
        st.stop()
    bar.progress(1.0, text=f"Hoàn tất · {state.elapsed}")
    st.success("Đã lưu vào thư mục output/")
    c1, c2 = st.columns(2)
    c1.download_button("Tải matrix.md", res["markdown"], "matrix.md")
    c2.download_button("Tải matrix.tex", res["latex"], "matrix.tex")
