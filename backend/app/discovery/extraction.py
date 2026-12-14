"""DQ4: Robust candidate extraction and deduplication.

Extracts opportunity candidates from live provider search outputs supporting:
1. Structured JSON responses (arrays or objects with opportunity lists).
2. Markdown tables without treating header or separator rows as opportunities.
3. Markdown links: [Opportunity Name](https://example.com).
4. Numbered and bulleted lists.
5. Strict anti-garbage filtering (rejects introductory text, disclaimers, generic links, empty titles).
6. URL validation (requires valid http/https scheme, domain with dot, no whitespace).
7. Deduplication by normalized URL and name/organization.
"""
from __future__ import annotations

import json
import re
from typing import Callable, Optional
from urllib.parse import urlsplit

from ..schemas import OpportunityCandidate
from .dedupe import deduplicate, normalize_url

_URL_REGEX = re.compile(r"https?://[^\s|)\]\"<>]+", re.IGNORECASE)
_MD_LINK_REGEX = re.compile(r"\[([^\]\n]{3,140})\]\((https?://[^\s\)\"\']+)\)", re.IGNORECASE)
_CITATION_MARKER = re.compile(
    r"(【[^】\n]{1,80}】|\[(?:cite|turn\d+search\d+)[^\]\n]{0,60}\])", re.IGNORECASE)
_DEADLINE_HINT = re.compile(
    r"\b(?:deadline|closes|applications? close|due)\s*[:\-]?\s*"
    r"([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})", re.IGNORECASE)
_COMPENSATION_HINT = re.compile(
    r"\b(?:fully funded|funding available|stipend|salary|paid|unpaid|"
    r"living allowance|tuition covered)\b", re.IGNORECASE)
_LOCATION_HINT = re.compile(
    r"\b(?:location|based in|hosted (?:at|in)|country)\s*[:\-]?\s*([A-Za-z ,\-]{2,60})",
    re.IGNORECASE)

_INTRO_PATTERNS = re.compile(
    r"^(here (are|is)|based on (your|the)|below (are|is)|i (have |)found|"
    r"search results|opportunities found|these (are|programs)|"
    r"note:|disclaimer:|please note|summary:|overview:|table of contents|"
    r"as requested|following (are|is)|according to|in summary|"
    r"we found|results matching)",
    re.IGNORECASE,
)

_GENERIC_TITLES = {
    "click here", "read more", "source", "link", "website", "official website",
    "apply here", "learn more", "here", "url", "details", "more info",
    "link to program", "apply now", "home page", "homepage", "program link",
    "view website", "visit website", "table of contents", "summary", "overview",
    "program details", "application link", "official page", "portal",
}

_TABLE_HEADER_TERMS = {
    "opportunity", "opportunities", "program", "programs", "name", "title",
    "host", "organization", "institution", "url", "link", "source",
    "source url", "details", "description", "action", "status", "deadline",
    "funding", "eligibility", "location",
}


def clean_url(raw: Optional[str]) -> Optional[str]:
    """Validates and cleans a URL, stripping trailing punctuation and markdown artifacts."""
    if not raw:
        return None
    url = raw.strip().replace("\u2011", "-")
    # Strip common trailing markdown or sentence punctuation
    url = url.rstrip(".,;:)>]'\"\\")
    url = url.lstrip("<'\"")
    if not (url.startswith("http://") or url.startswith("https://")):
        return None
    try:
        parts = urlsplit(url)
        if not parts.netloc or "." not in parts.netloc:
            return None
        if len(parts.netloc) < 4:
            return None
        if any(c in parts.netloc for c in " \t\n\r[]()<>\"'\\"):
            return None
        return url
    except Exception:
        return None


def clean_title(raw: Optional[str]) -> Optional[str]:
    """Normalizes title string, strips markdown and numbers, and rejects generic/intro text."""
    if not raw:
        return None
    title = re.sub(r"[*#|`_]", "", raw).strip()
    title = re.sub(r"^\d+[\.\)\-:]\s*", "", title).strip(" -–—:")
    # Markdown links such as "- [Programme](https://...)" keep the link text
    # only, so a block parser does not duplicate a malformed title.
    link = _MD_LINK_REGEX.search(title)
    if link:
        title = link.group(1)
    title = " ".join(title.split())

    if len(title) < 4 or len(title) > 160:
        return None
    if title.lower() in _GENERIC_TITLES:
        return None
    if _INTRO_PATTERNS.search(title):
        return None
    if title.startswith("http://") or title.startswith("https://"):
        return None
    return title


def _is_table_separator_row(line: str) -> bool:
    """Returns True if the line is a markdown table separator row like |---|---|."""
    stripped = line.strip()
    if not stripped or "|" not in stripped:
        return False
    # If after removing |, -, :, and whitespace nothing remains, it is a separator
    cleaned = re.sub(r"[\s\-:|]", "", stripped)
    return len(cleaned) == 0 and "--" in stripped


def _is_table_header_row(cells: list[str]) -> bool:
    """Returns True if all or most cells match typical table header terms."""
    if not cells:
        return False
    cleaned_cells = [re.sub(r"[*#_]", "", c).strip().lower() for c in cells if c.strip()]
    if not cleaned_cells:
        return False
    header_hits = sum(1 for c in cleaned_cells if c in _TABLE_HEADER_TERMS)
    return header_hits >= max(1, len(cleaned_cells) // 2)


def _text_field(value: object) -> Optional[str]:
    """Only real strings become unverified extraction hints (wrong types ignored)."""
    return value.strip()[:300] if isinstance(value, str) and value.strip() else None


def _string_list(value: object) -> list[str]:
    if isinstance(value, str):
        return [value.strip()[:120]] if value.strip() else []
    if not isinstance(value, (list, tuple)):
        return []
    out: list[str] = []
    for item in value:
        if isinstance(item, str) and item.strip():
            text = item.strip()[:120]
            if text not in out:
                out.append(text)
    return out


def normalize_citations(value: object) -> list[str]:
    """Keeps only compact citation markers, never URLs or raw provider text.

    A citation is attribution metadata, not a source: missing or malformed
    citations never create a URL or a verified claim.
    """
    if value is None:
        return []
    raw = _string_list(value) if isinstance(value, (list, tuple)) else [str(value)]
    out: list[str] = []
    for item in raw:
        for marker in _CITATION_MARKER.findall(item):
            if marker not in out:
                out.append(marker)
    return out


def _attach_context(candidate: OpportunityCandidate, raw: str) -> OpportunityCandidate:
    """Attaches unverified structured hints; never overwrites a present value."""
    if not candidate.location_text:
        m = _LOCATION_HINT.search(raw)
        if m:
            candidate.location_text = m.group(1).strip()[:120]
    if not candidate.deadline_text:
        m = _DEADLINE_HINT.search(raw)
        if m:
            candidate.deadline_text = m.group(1).strip()[:120]
    if not candidate.compensation_text:
        m = _COMPENSATION_HINT.search(raw)
        if m:
            candidate.compensation_text = m.group(0).strip()[:120]
    candidate.citations = normalize_citations(candidate.citations + [raw])
    return candidate


def extract_json_candidates(
    text: str,
    default_source: str = "live_search",
    default_via: str = "groq_browser_search",
    *,
    allow_missing_url: bool = False,
) -> Optional[list[OpportunityCandidate]]:
    """Attempts to parse structured JSON from text or code blocks."""
    candidates: list[OpportunityCandidate] = []
    blocks_to_try: list[str] = [text.strip()]

    # Extract JSON code blocks if present
    for match in re.finditer(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE):
        blocks_to_try.append(match.group(1).strip())

    for block in blocks_to_try:
        if not (block.startswith("[") or block.startswith("{")):
            continue
        try:
            parsed = json.loads(block)
        except Exception:
            continue

        items: list[dict] = []
        if isinstance(parsed, list):
            items = [x for x in parsed if isinstance(x, dict)]
        elif isinstance(parsed, dict):
            for k in ("opportunities", "candidates", "programs", "scholarships", "results", "items"):
                if isinstance(parsed.get(k), list):
                    items = [x for x in parsed[k] if isinstance(x, dict)]
                    break

        for item in items:
            raw_name = (
                item.get("name")
                or item.get("title")
                or item.get("program_name")
                or item.get("opportunity")
            )
            raw_url = (
                item.get("url")
                or item.get("link")
                or item.get("source_url")
                or item.get("official_url")
            )
            org = item.get("organization") or item.get("org") or item.get("host") or item.get("institution")
            evidence = item.get("evidence") or item.get("raw_details") or item.get("description")
            details = evidence or item.get("details") or json.dumps(item)

            name = clean_title(raw_name)
            url = clean_url(raw_url)
            if name and (url or allow_missing_url):
                candidate = OpportunityCandidate(
                    name=name,
                    organization=clean_title(org),
                    url=url,
                    source=default_source,
                    discovered_via=default_via,
                    raw_details=str(details)[:600],
                    opportunity_type=_text_field(
                        item.get("opportunity_type") or item.get("type")),
                    objective_ids=_string_list(
                        item.get("objective_ids")
                        if "objective_ids" in item else item.get("objective_id")),
                    location_text=_text_field(item.get("location") or item.get("location_text")),
                    deadline_text=_text_field(item.get("deadline_text")),
                    compensation_text=_text_field(item.get("compensation_text")),
                    citations=normalize_citations(item.get("citations") or item.get("citation")),
                )
                candidates.append(_attach_context(candidate, str(details)[:600]))

        if candidates:
            return deduplicate(candidates)

    return None


def extract_markdown_table_candidates(
    text: str,
    default_source: str = "live_search",
    default_via: str = "groq_browser_search",
) -> list[OpportunityCandidate]:
    """Extracts candidates from markdown tables while strictly ignoring headers and separators."""
    candidates: list[OpportunityCandidate] = []
    lines = text.splitlines()

    for line in lines:
        if "|" not in line:
            continue
        if _is_table_separator_row(line):
            continue

        raw_cells = [c.strip() for c in line.split("|")]
        # Filter out outer empty cells from leading/trailing pipe
        if line.strip().startswith("|") and raw_cells:
            raw_cells = raw_cells[1:]
        if line.strip().endswith("|") and raw_cells:
            raw_cells = raw_cells[:-1]

        if not raw_cells or _is_table_header_row(raw_cells):
            continue

        # Look for markdown link in any cell
        md_match = None
        for cell in raw_cells:
            md_match = _MD_LINK_REGEX.search(cell)
            if md_match:
                break

        url: Optional[str] = None
        title: Optional[str] = None
        org: Optional[str] = None

        if md_match:
            title = clean_title(md_match.group(1))
            url = clean_url(md_match.group(2))
        else:
            # Find which cell contains the URL
            url_cell_idx = -1
            for idx, cell in enumerate(raw_cells):
                found_urls = _URL_REGEX.findall(cell)
                if found_urls:
                    url = clean_url(found_urls[0])
                    if url:
                        url_cell_idx = idx
                        break

            if url and url_cell_idx >= 0:
                # Find title from other cells
                for idx, cell in enumerate(raw_cells):
                    if idx == url_cell_idx:
                        continue
                    candidate_title = clean_title(cell)
                    if candidate_title and len(candidate_title) >= 4:
                        if not title:
                            title = candidate_title
                        elif not org:
                            org = candidate_title

        if title and url:
            candidates.append(_attach_context(OpportunityCandidate(
                name=title,
                organization=org,
                url=url,
                source=default_source,
                discovered_via=default_via,
                raw_details=line[:600],
            ), line))

    return candidates


def extract_markdown_link_candidates(
    text: str,
    default_source: str = "live_search",
    default_via: str = "groq_browser_search",
) -> list[OpportunityCandidate]:
    """Extracts candidates from markdown links [Opportunity Name](URL)."""
    candidates: list[OpportunityCandidate] = []
    lines = text.splitlines()

    for line in lines:
        # Ignore markdown table rows here (handled by table parser)
        if line.strip().startswith("|") and line.strip().endswith("|"):
            continue
        for match in _MD_LINK_REGEX.finditer(line):
            link_text = match.group(1).strip()
            raw_url = match.group(2).strip()
            url = clean_url(raw_url)
            if not url:
                continue

            title = clean_title(link_text)
            # If the link text was generic (e.g. "[Official Website]"), look for title in line
            if not title:
                bold_match = re.search(r"\*\*([^*]{4,120})\*\*", line)
                if bold_match:
                    title = clean_title(bold_match.group(1))

            if title and url:
                candidates.append(_attach_context(OpportunityCandidate(
                    name=title,
                    url=url,
                    source=default_source,
                    discovered_via=default_via,
                    raw_details=line[:600],
                ), line))

    return candidates


def extract_block_candidates(
    text: str,
    default_source: str = "live_search",
    default_via: str = "groq_browser_search",
) -> list[OpportunityCandidate]:
    """Extracts candidates from numbered or bulleted text blocks."""
    candidates: list[OpportunityCandidate] = []
    blocks = re.split(r"\n(?=(?:\d+\.|\*|\-|\#\#+)\s+)", text)

    for block in blocks:
        stripped = block.strip()
        if not stripped:
            continue
        first_line = stripped.splitlines()[0].strip()

        # Check for introductory sentence rejection
        if _INTRO_PATTERNS.search(first_line):
            continue

        urls = _URL_REGEX.findall(stripped)
        url = clean_url(urls[0]) if urls else None
        citations = normalize_citations(stripped)
        # DQ4: citation-only entries are kept honestly as "no URL" (they count
        # in unchecked_without_url); they are never turned into a source URL.
        if not url and not citations:
            continue

        # Extract title from first line, heading, or bold text
        bold_match = re.search(r"\*\*([^*]{4,140})\*\*", first_line)
        if bold_match:
            title = clean_title(bold_match.group(1))
        else:
            title = clean_title(first_line)

        if not title:
            continue

        candidates.append(_attach_context(OpportunityCandidate(
            name=title,
            url=url,
            source=default_source,
            discovered_via=default_via,
            raw_details=stripped[:600],
            citations=citations,
        ), stripped))

    return candidates


def extract_candidates(
    text: str,
    default_source: str = "live_search",
    default_via: str = "groq_browser_search",
) -> list[OpportunityCandidate]:
    """High-reliability candidate extractor for provider search responses.

    Executes structured JSON extraction first, then aggregates and deduplicates
    candidates from tables, markdown links, and structured blocks.
    """
    if not text or not text.strip():
        return []

    # 1. Prefer structured JSON if present
    json_cands = extract_json_candidates(text, default_source, default_via)
    if json_cands:
        return json_cands

    # 2. Gather candidates from markdown tables, links, and blocks
    gathered: list[OpportunityCandidate] = []
    gathered.extend(extract_markdown_table_candidates(text, default_source, default_via))
    gathered.extend(extract_markdown_link_candidates(text, default_source, default_via))
    gathered.extend(extract_block_candidates(text, default_source, default_via))

    # 3. Deduplicate by normalized URL and name/organization
    return deduplicate(gathered)


_STOPWORDS = frozenset({
    "a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or",
    "the", "to", "with", "official", "call", "program", "programme",
})


def _norm_match_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def _significant_tokens(value: str) -> set[str]:
    return {
        tok for tok in _norm_match_text(value).split()
        if len(tok) >= 2 and tok not in _STOPWORDS
    }


def extract_search_tool_results(executed_tools: object) -> list[dict[str, str]]:
    """Safely collect valid search_results.results entries from Groq executed_tools."""
    if not isinstance(executed_tools, list):
        return []
    out: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for tool in executed_tools:
        if not isinstance(tool, dict):
            continue
        sr = tool.get("search_results")
        if not isinstance(sr, dict):
            continue
        results = sr.get("results")
        if not isinstance(results, list):
            continue
        for item in results:
            if not isinstance(item, dict):
                continue
            url = clean_url(item.get("url") if isinstance(item.get("url"), str) else None)
            title = item.get("title") if isinstance(item.get("title"), str) else ""
            if not url or not title.strip():
                continue
            norm_u = normalize_url(url)
            if norm_u in seen_urls:
                continue
            seen_urls.add(norm_u)
            out.append({
                "title": title.strip(),
                "url": url,
                "content": item.get("content") if isinstance(item.get("content"), str) else "",
            })
    return out


def _score_search_result_match(candidate: OpportunityCandidate, res: dict[str, str]) -> float:
    """Return conservative confidence score for matching a URL-less candidate to a search result."""
    norm_name = _norm_match_text(candidate.name)
    norm_title = _norm_match_text(res["title"])
    if not norm_name or not norm_title:
        return 0.0

    name_tokens = _significant_tokens(candidate.name)
    title_tokens = _significant_tokens(res["title"])
    if not name_tokens or not title_tokens:
        return 0.0

    shared = name_tokens & title_tokens
    overlap = len(shared) / len(name_tokens)

    host = (urlsplit(res["url"]).hostname or "").lower()
    org_tokens = _significant_tokens(candidate.organization or "")
    host_hit = any(tok in host for tok in (org_tokens or name_tokens) if len(tok) >= 4)

    # Exact / near-exact normalized title containment
    if len(norm_name) >= 8 and (norm_name == norm_title or (norm_name in norm_title and overlap >= 0.7)):
        return 1.0 if host_hit else 0.92
    if len(norm_title) >= 8 and norm_title in norm_name and overlap >= 0.7:
        return 0.90

    # Conservative multi-token overlap rule (requires >= 2 shared tokens)
    if len(shared) < 2:
        return 0.0
    if overlap >= 0.75:
        return 0.85 if host_hit else 0.78
    if overlap >= 0.50 and host_hit:
        return 0.72
    return 0.0


def resolve_candidate_urls_from_search_results(
    candidates: list[OpportunityCandidate],
    search_results: list[dict[str, str]],
) -> list[OpportunityCandidate]:
    """Resolve missing URLs conservatively from executed_tools.search_results without
    altering candidates that already carry valid URLs or injecting uncurated results."""
    if not candidates or not search_results:
        return candidates

    resolved: list[OpportunityCandidate] = []
    for cand in candidates:
        if clean_url(cand.url):
            resolved.append(cand)
            continue

        scored: list[tuple[float, str]] = []
        for res in search_results:
            s = _score_search_result_match(cand, res)
            if s >= 0.70:
                scored.append((s, res["url"]))
        if scored:
            scored.sort(key=lambda pair: pair[0], reverse=True)
            best_score, best_url = scored[0]
            # Avoid guessing on ambiguous near-ties across different URLs
            if len(scored) == 1 or (best_score - scored[1][0]) >= 0.05 or normalize_url(best_url) == normalize_url(scored[1][1]):
                cand = cand.model_copy(update={"url": best_url})

        if cand.url or cand.citations:
            resolved.append(cand)

    return deduplicate(resolved)


def extract_candidates_from_groq_response(
    data: dict,
    *,
    default_source: str = "live_search",
    default_via: str = "groq_browser_search",
    text_extractor: Optional[Callable[[str], list[OpportunityCandidate]]] = None,
) -> list[OpportunityCandidate]:
    """Parse Groq Chat Completions response keeping message.content primary, ignoring
    message.reasoning, and using executed_tools.search_results only as a bounded
    URL-resolution fallback for URL-less extracted candidates."""
    choices = data.get("choices") if isinstance(data, dict) else None
    msg = ((choices or [{}])[0] or {}).get("message") if isinstance(choices, list) and choices else {}
    if not isinstance(msg, dict):
        return []

    content = msg.get("content") if isinstance(msg.get("content"), str) else ""
    if not content.strip():
        return []

    search_results = extract_search_tool_results(msg.get("executed_tools"))

    candidates: Optional[list[OpportunityCandidate]] = None
    if search_results:
        candidates = extract_json_candidates(
            content,
            default_source,
            default_via,
            allow_missing_url=True,
        )
    if not candidates:
        extractor = text_extractor or (
            lambda txt: extract_candidates(txt, default_source=default_source, default_via=default_via)
        )
        candidates = extractor(content)

    if not candidates:
        return []

    if search_results:
        return resolve_candidate_urls_from_search_results(candidates, search_results)
    return deduplicate(candidates)
