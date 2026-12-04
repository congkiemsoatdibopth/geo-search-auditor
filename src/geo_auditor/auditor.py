import json
import re
from typing import List, Tuple
from urllib.parse import urljoin, urlparse

import httpx
import trafilatura
from bs4 import BeautifulSoup

from .models import (
    BotAccessStatus,
    ContentMetrics,
    GeoAuditReport,
    LlmsTxtStatus,
)

AI_BOTS = [
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-Web",
    "PerplexityBot",
    "Google-Extended",
    "Applebot-Extended",
]

DEFAULT_HEADERS = {
    "User-Agent": "GEO-Search-Auditor/0.1 (+https://github.com/congkiemsoatdibopth/geo-search-auditor)"
}


def parse_robots_for_bots(robots_content: str, bots: List[str]) -> List[BotAccessStatus]:
    """Simple parser to check if specific AI user-agents are blocked via Disallow: /."""
    lines = [line.strip() for line in robots_content.splitlines() if line.strip() and not line.strip().startswith("#")]
    
    rules: dict[str, List[str]] = {}
    current_agents: List[str] = []

    for line in lines:
        lower = line.lower()
        if lower.startswith("user-agent:"):
            agent = line.split(":", 1)[1].strip()
            if current_agents and rules.get(current_agents[-1]):
                current_agents = [agent]
            else:
                current_agents.append(agent)
            rules.setdefault(agent, [])
        elif lower.startswith("disallow:") and current_agents:
            path = line.split(":", 1)[1].strip()
            for agent in current_agents:
                rules[agent].append(path)

    results: List[BotAccessStatus] = []
    wildcard_blocks = rules.get("*", [])

    for bot in bots:
        bot_blocks = rules.get(bot, None)
        if bot_blocks is not None:
            if "/" in bot_blocks:
                results.append(BotAccessStatus(bot_name=bot, allowed=False, rule_matched=f"User-agent: {bot} -> Disallow: /"))
            else:
                results.append(BotAccessStatus(bot_name=bot, allowed=True, rule_matched=f"User-agent: {bot} (explicitly permitted)"))
        else:
            if "/" in wildcard_blocks:
                results.append(BotAccessStatus(bot_name=bot, allowed=False, rule_matched="User-agent: * -> Disallow: /"))
            else:
                results.append(BotAccessStatus(bot_name=bot, allowed=True, rule_matched="Allowed by default"))
    return results


def extract_schema_types(soup: BeautifulSoup) -> Tuple[int, List[str]]:
    """Extract JSON-LD script blocks and collect @type values."""
    scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
    found_types: List[str] = []

    def _collect_types(obj):
        if isinstance(obj, dict):
            if "@type" in obj:
                t = obj["@type"]
                if isinstance(t, list):
                    found_types.extend([str(x) for x in t])
                else:
                    found_types.append(str(t))
            for v in obj.values():
                _collect_types(v)
        elif isinstance(obj, list):
            for item in obj:
                _collect_types(item)

    for s in scripts:
        raw = s.string or s.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            _collect_types(data)
        except json.JSONDecodeError:
            continue

    unique_types = sorted(set(found_types))
    return len(scripts), unique_types


async def check_llms_file(client: httpx.AsyncClient, root_url: str, filename: str) -> LlmsTxtStatus:
    target = urljoin(root_url, f"/{filename}")
    try:
        resp = await client.get(target, follow_redirects=True)
        content_type = resp.headers.get("content-type", "").lower()
        if resp.status_code == 200 and "text/html" not in content_type:
            text = resp.text.strip()
            lines = text.splitlines()
            has_h1 = any(line.startswith("# ") for line in lines[:5])
            return LlmsTxtStatus(
                exists=True,
                url=target,
                status_code=resp.status_code,
                has_h1_title=has_h1,
                line_count=len(lines),
            )
        return LlmsTxtStatus(exists=False, url=target, status_code=resp.status_code)
    except httpx.RequestError:
        return LlmsTxtStatus(exists=False, url=target, status_code=None)


async def run_geo_audit(url: str, timeout: float = 10.0) -> GeoAuditReport:
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    parsed = urlparse(url)
    root_url = f"{parsed.scheme}://{parsed.netloc}"

    async with httpx.AsyncClient(headers=DEFAULT_HEADERS, timeout=timeout) as client:
        page_resp = await client.get(url, follow_redirects=True)
        html = page_resp.text

        # Check robots.txt
        robots_url = urljoin(root_url, "/robots.txt")
        robots_found = False
        robots_text = ""
        try:
            r_resp = await client.get(robots_url, follow_redirects=True)
            if r_resp.status_code == 200 and "text/plain" in r_resp.headers.get("content-type", "").lower():
                robots_found = True
                robots_text = r_resp.text
        except httpx.RequestError:
            pass

        bot_statuses = parse_robots_for_bots(robots_text, AI_BOTS)
        llms_status = await check_llms_file(client, root_url, "llms.txt")
        llms_full_status = await check_llms_file(client, root_url, "llms-full.txt")

    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    meta_desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    meta_desc = meta_desc_tag["content"].strip() if meta_desc_tag and meta_desc_tag.get("content") else None
    canonical_tag = soup.find("link", attrs={"rel": lambda x: x and "canonical" in x})
    canonical_url = canonical_tag["href"].strip() if canonical_tag and canonical_tag.get("href") else None

    extracted_md = trafilatura.extract(html, output_format="markdown") or ""
    raw_bytes = len(html.encode("utf-8"))
    extracted_chars = len(extracted_md)
    words = len(extracted_md.split())
    ratio = round((extracted_chars / raw_bytes) * 100, 2) if raw_bytes > 0 else 0.0

    json_ld_count, schema_types = extract_schema_types(soup)

    content_metrics = ContentMetrics(
        title=title,
        meta_description=meta_desc,
        canonical_url=canonical_url,
        raw_html_bytes=raw_bytes,
        extracted_text_chars=extracted_chars,
        word_count=words,
        text_to_html_ratio=ratio,
        json_ld_blocks=json_ld_count,
        schema_types=schema_types,
    )

    # Calculate GEO Score & Recommendations
    score = 0
    recs: List[str] = []

    allowed_bots = sum(1 for b in bot_statuses if b.allowed)
    if allowed_bots == len(AI_BOTS):
        score += 30
    elif allowed_bots > 0:
        score += int((allowed_bots / len(AI_BOTS)) * 30)
        recs.append("Some AI search crawlers are blocked in robots.txt. Review Disallow rules for OAI-SearchBot, ClaudeBot, and PerplexityBot.")
    else:
        recs.append("All AI crawlers are blocked in robots.txt. AI search engines cannot index your content.")

    if llms_status.exists:
        score += 20
        if not llms_status.has_h1_title:
            recs.append("llms.txt exists but lacks a top-level Markdown H1 title (# Site Name) on the first lines.")
    else:
        recs.append("Add a /llms.txt file at the root domain to guide LLMs to your core documentation and entity pages.")

    if llms_full_status.exists:
        score += 10

    if json_ld_count > 0:
        score += 20
    else:
        recs.append("No JSON-LD structured data detected. Add Schema.org (@graph) markup to clarify entity relationships.")

    if words >= 250 and ratio >= 5.0:
        score += 20
    elif words > 50:
        score += 10
        recs.append("Low readable text-to-HTML ratio or thin content. Ensure key content is server-rendered rather than hidden behind client-side JS.")
    else:
        recs.append("Very little extractable text found. Your page may rely heavily on client-side JavaScript rendering.")

    return GeoAuditReport(
        target_url=str(page_resp.url),
        root_domain=parsed.netloc,
        http_status=page_resp.status_code,
        geo_score=min(score, 100),
        robots_txt_found=robots_found,
        ai_bots=bot_statuses,
        llms_txt=llms_status,
        llms_full_txt=llms_full_status,
        content=content_metrics,
        recommendations=recs,
    )
