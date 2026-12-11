"""Agent 1 - Document Ingestion & Parser."""
import re
from collections import Counter
from pathlib import Path

from .schemas import Chunk, Paper

# canonical section -> từ khóa (EN + VI)
SECTION_KEYS = {
    "abstract": ["abstract", "tóm tắt"],
    "introduction": ["introduction", "giới thiệu", "mở đầu", "đặt vấn đề"],
    "related": ["related work", "background", "literature", "tổng quan", "cơ sở lý thuyết"],
    "method": ["method", "approach", "model", "framework", "phương pháp", "mô hình"],
    "experiment": ["experiment", "setup", "dataset", "data", "thực nghiệm", "dữ liệu"],
    "results": ["result", "evaluation", "discussion", "analysis", "kết quả", "thảo luận"],
    "conclusion": ["conclusion", "future work", "kết luận", "hướng phát triển"],
    "references": ["reference", "bibliography", "tài liệu tham khảo"],
}
HEAD_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?|[IVX]+\.)?\s*([A-Za-zÀ-ỹ][^\n]{2,70})\s*$")
MAX_CHARS = 3000


def canonical(title: str) -> str | None:
    t = title.lower()
    for name, keys in SECTION_KEYS.items():
        if any(t.startswith(k) or t == k for k in keys):
            return name
    return None


def _clean(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)            # nối từ bị ngắt dòng
    text = text.replace("\u00ad", "").replace("\x0c", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _read_pdf(path: Path) -> str:
    import fitz  # pymupdf
    pages = [p.get_text("text") for p in fitz.open(path)]
    if len(pages) >= 4:  # bỏ header/footer lặp lại
        cnt = Counter(l.strip() for p in pages for l in set(p.splitlines()) if l.strip())
        noisy = {l for l, c in cnt.items() if c >= len(pages) * 0.5 and len(l) < 100}
        pages = ["\n".join(l for l in p.splitlines() if l.strip() not in noisy) for p in pages]
    pages = ["\n".join(l for l in p.splitlines() if not re.fullmatch(r"\s*\d{1,4}\s*", l)) for p in pages]
    return "\n\n".join(pages)


def _read_docx(path: Path) -> str:
    import docx
    d = docx.Document(path)
    out = []
    for p in d.paragraphs:
        if p.style.name.lower().startswith("heading") and p.text.strip():
            out.append(f"\n{p.text.strip()}\n")
        else:
            out.append(p.text)
    return "\n".join(out)


def _read_tex(path: Path) -> str:
    s = path.read_text(errors="ignore")
    s = re.sub(r"(?<!\\)%.*", "", s)                              # comment
    m = re.search(r"\\begin\{document\}(.*)\\end\{document\}", s, re.S)
    s = m.group(1) if m else s
    s = re.sub(r"\\begin\{abstract\}", "\nAbstract\n", s)
    s = re.sub(r"\\end\{abstract\}", "\n", s)
    s = re.sub(r"\\(?:sub)*section\*?\{([^}]*)\}", r"\n\1\n", s)
    s = re.sub(r"\\(?:cite|ref|label)\w*\{[^}]*\}", "", s)
    s = re.sub(r"\\(?:textbf|textit|emph|texttt)\{([^}]*)\}", r"\1", s)
    return s


def read_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _read_pdf(path)
    if ext == ".docx":
        return _read_docx(path)
    if ext == ".tex":
        return _read_tex(path)
    if ext in (".txt", ".md"):
        return path.read_text(errors="ignore")
    raise ValueError(f"Định dạng chưa hỗ trợ: {ext}")


def split_sections(text: str) -> list[tuple[str, str, str]]:
    """-> [(canonical, title, body)]"""
    secs, cur = [], ["front", "Front matter", []]
    for line in text.splitlines():
        m = HEAD_RE.match(line)
        c = canonical(m.group(1)) if m and len(line) < 80 and ":" not in line and not line.rstrip().endswith(".") else None
        if c:
            secs.append((cur[0], cur[1], "\n".join(cur[2])))
            cur = [c, m.group(1).strip(), []]
        else:
            cur[2].append(line)
    secs.append((cur[0], cur[1], "\n".join(cur[2])))
    return [s for s in secs if s[2].strip()]


def chunk_section(sec: str, title: str, body: str) -> list[Chunk]:
    paras, chunks, buf, i = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()], [], "", 1
    for p in paras:
        if buf and len(buf) + len(p) > MAX_CHARS:
            chunks.append(Chunk(id=f"{sec}#{i}", section=sec, title=title, text=buf)); i += 1; buf = ""
        buf += ("\n\n" if buf else "") + p
    if buf:
        chunks.append(Chunk(id=f"{sec}#{i}", section=sec, title=title, text=buf))
    return chunks


def parse_document(path: str | Path) -> Paper:
    path = Path(path)
    text = _clean(read_text(path))
    chunks: list[Chunk] = []
    for sec, title, body in split_sections(text):
        chunks += chunk_section(sec, title, body)
    first = next((l.strip() for l in text.splitlines() if l.strip()), path.stem)
    return Paper(paper_id=path.stem, title=first[:150], source=str(path), chunks=chunks)
