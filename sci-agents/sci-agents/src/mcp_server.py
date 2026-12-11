"""MCP server (stdio) cấp công cụ đọc tài liệu cho OpenCode."""
from mcp.server.fastmcp import FastMCP

from .agent1_parser import parse_document
from . import pipeline

mcp = FastMCP("sci-docs")


@mcp.tool()
def list_sections(path: str) -> str:
    """Liệt kê các phân mục và số đoạn của một tài liệu (.pdf/.docx/.tex/.txt)."""
    p = parse_document(path)
    seen: dict[str, int] = {}
    for c in p.chunks:
        seen[c.section] = seen.get(c.section, 0) + 1
    return "\n".join(f"{k}: {v} chunk" for k, v in seen.items())


@mcp.tool()
def read_chunk(path: str, chunk_id: str) -> str:
    """Đọc một đoạn theo id (vd 'method#1')."""
    for c in parse_document(path).chunks:
        if c.id == chunk_id:
            return c.text
    return "Không tìm thấy chunk"


@mcp.tool()
def build_matrix(paths: list[str], outdir: str = "output") -> str:
    """Chạy toàn bộ pipeline và trả về ma trận Markdown."""
    return pipeline.run(paths, outdir, on_progress=lambda m: None)["markdown"]


if __name__ == "__main__":
    mcp.run()
