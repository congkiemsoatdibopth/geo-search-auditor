from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class BotAccessStatus(BaseModel):
    bot_name: str
    allowed: bool
    rule_matched: Optional[str] = None


class LlmsTxtStatus(BaseModel):
    exists: bool
    url: str
    status_code: Optional[int] = None
    has_h1_title: bool = False
    line_count: int = 0


class ContentMetrics(BaseModel):
    title: Optional[str] = None
    meta_description: Optional[str] = None
    canonical_url: Optional[str] = None
    raw_html_bytes: int = 0
    extracted_text_chars: int = 0
    word_count: int = 0
    text_to_html_ratio: float = 0.0
    json_ld_blocks: int = 0
    schema_types: List[str] = Field(default_factory=list)


class GeoAuditReport(BaseModel):
    target_url: str
    root_domain: str
    http_status: int
    geo_score: int = Field(ge=0, le=100)
    robots_txt_found: bool
    ai_bots: List[BotAccessStatus]
    llms_txt: LlmsTxtStatus
    llms_full_txt: LlmsTxtStatus
    content: ContentMetrics
    recommendations: List[str]
