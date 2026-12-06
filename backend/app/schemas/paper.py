
from pydantic import BaseModel


class PageText(BaseModel):
    page_number: int
    text: str


class PaperExtractionResponse(BaseModel):
    filename: str
    total_pages: int
    pages: list[PageText]


class ResearchSection(BaseModel):
    section_name: str
    start_page: int
    text: str


class ResearchAnalysisResponse(BaseModel):
    filename: str
    total_pages: int
    detected_sections: int
    sections: list[ResearchSection]
