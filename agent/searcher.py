"""
Web search and page fetching for product review context.
Uses ddgs (DuckDuckGo) and httpx + BeautifulSoup for scraping.
"""

import time
from dataclasses import dataclass
from typing import List

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS

from config import (
    MAX_RESULTS_PER_QUERY,
    PAGE_TRUNCATE_CHARS,
    REQUEST_TIMEOUT_SECONDS,
    SEARCH_DELAY_SECONDS,
    USER_AGENT,
)

HEADERS = {"User-Agent": USER_AGENT}


@dataclass
class ContextBundle:
    """Collected web content and URLs for the analyzer."""

    content: str
    urls: List[str]


def _search_queries(product: str) -> List[str]:
    """Build the four targeted search queries for a product."""
    return [
        f'"{product}" reviews site:reddit.com',
        f'"{product}" skincare review ingredients',
        f'"{product}" dermatologist review',
        f'"{product}" rating sephora OR paulaschoice OR byrdie',
    ]


def _fetch_page_text(url: str) -> str | None:
    """
    Fetch URL and return plain text, truncated.
    Returns None on any failure (timeout, non-200, parse error).
    """
    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS, headers=HEADERS) as client:
            resp = client.get(url)
            resp.raise_for_status()
    except Exception:
        return None
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        text = " ".join(text.split())
        return text[:PAGE_TRUNCATE_CHARS] if text else None
    except Exception:
        return None


def search_and_fetch(product: str) -> ContextBundle:
    """
    Run four DuckDuckGo queries, fetch top 3 URLs per query, and collect
    page text into a single context bundle.
    Rate-limits with 1s delay between queries. Skips failed fetches.
    """
    queries = _search_queries(product)
    seen_urls: set[str] = set()
    content_parts: List[str] = []
    urls_list: List[str] = []

    print("  [1/3] Search: initializing ddgs…")
    ddgs = DDGS()
    for i, q in enumerate(queries):
        if i > 0:
            time.sleep(SEARCH_DELAY_SECONDS)
        print(f"  [1/3] Search: query {i+1}/4 …")
        try:
            results = list(ddgs.text(q, max_results=MAX_RESULTS_PER_QUERY))
        except Exception as e:
            print(f"  [1/3] Search: query {i+1} failed: {e}")
            results = []
        for r in results[:MAX_RESULTS_PER_QUERY]:
            url = (r.get("href") or r.get("link") or "").strip()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            print(f"  [1/3] Search: fetching {url[:60]}…")
            text = _fetch_page_text(url)
            if text:
                content_parts.append(f"URL: {url}\n\n{text}")
                urls_list.append(url)
                print(f"  [1/3] Search: got {len(text)} chars")
            else:
                print(f"  [1/3] Search: fetch failed or empty")

    content = "\n\n---\n\n".join(content_parts) if content_parts else ""
    print(f"  [1/3] Search: done — {len(urls_list)} URLs, {len(content)} chars total")
    return ContextBundle(content=content, urls=urls_list)
