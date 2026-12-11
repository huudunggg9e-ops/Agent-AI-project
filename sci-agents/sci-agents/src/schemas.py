from pydantic import BaseModel, Field


class Chunk(BaseModel):
    id: str            # vd "method#2"
    section: str       # canonical: abstract/introduction/related/method/...
    title: str
    text: str


class Paper(BaseModel):
    paper_id: str
    title: str
    source: str
    chunks: list[Chunk]


class Answer(BaseModel):
    answer: str = "Không đề cập"
    quote: str = ""
    location: str = ""
    verified: bool = False   # quote có thật sự nằm trong văn bản gốc?


class PaperAnalysis(BaseModel):
    paper_id: str
    title: str
    answers: dict[str, Answer] = Field(default_factory=dict)  # key = criterion id


class Synthesis(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)     # key = criterion id
