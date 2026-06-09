"""Web search and URL fetching tools — zero extra dependencies (uses httpx)."""

from __future__ import annotations

import re
from html import unescape
from typing import Any
from urllib.parse import quote, urljoin

import httpx

from mragent.tools.base import Tool, ToolResult


# Shared HTTP client config
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_TIMEOUT = httpx.Timeout(15.0, connect=10.0)


def _strip_html(html: str) -> str:
    """Strip HTML tags and decode entities."""
    text = re.sub(r"<[^>]+>", "", html)
    text = unescape(text)
    return text.strip()


def _clean_ddg_url(href: str) -> str:
    """Extract the real URL from DuckDuckGo's redirect wrapper."""
    # DDG wraps URLs like //duckduckgo.com/l/?uddg=https%3A%2F%2F...&rut=...
    import urllib.parse
    if "uddg=" in href:
        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        if "uddg" in parsed:
            return parsed["uddg"][0]
    # Some results have direct URLs
    if href.startswith("http"):
        return href
    return href


class WebSearchTool(Tool):
    """Search the web using DuckDuckGo — no API key, no Playwright."""

    name = "web_search"
    description = (
        "Search the web using DuckDuckGo and return results with titles, URLs, "
        "and snippets. Use this for current events, real-time information, news, "
        "sports scores, documentation lookups, or anything requiring up-to-date data. "
        "No API key or browser required."
    )
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query.",
            },
            "num_results": {
                "type": "integer",
                "description": "Number of results to return. Default 5, max 10.",
            },
        },
        "required": ["query"],
    }

    async def execute(self, query: str, num_results: int = 5, **kw) -> ToolResult:
        num_results = max(1, min(num_results, 10))

        # Try DuckDuckGo Lite (plain HTML, most reliable)
        result = await self._search_ddg_lite(query, num_results)
        if result:
            return result

        # Fallback: DuckDuckGo HTML
        result = await self._search_ddg_html(query, num_results)
        if result:
            return result

        return ToolResult(
            content=f"Web search returned no results for: {query}\n\n"
            "This could be due to rate limiting or connectivity issues. "
            "Try rephrasing the query or try again shortly.",
        )

    async def _search_ddg_lite(self, query: str, num_results: int) -> ToolResult | None:
        """Search using DuckDuckGo Lite (plain HTML, no JS)."""
        try:
            async with httpx.AsyncClient(
                headers=_HEADERS, timeout=_TIMEOUT, follow_redirects=True
            ) as client:
                resp = await client.post(
                    "https://lite.duckduckgo.com/lite/",
                    data={"q": query},
                )
                resp.raise_for_status()
                html = resp.text

            return self._parse_ddg_lite(html, query, num_results)
        except Exception:
            return None

    def _parse_ddg_lite(self, html: str, query: str, num_results: int) -> ToolResult | None:
        """Parse DuckDuckGo Lite HTML results."""
        results: list[str] = []

        # DDG Lite uses a table-based layout
        # Each result has: link in <a class="result-link"> and snippet in <td class="result-snippet">
        link_pattern = re.compile(
            r'<a[^>]*class="result-link"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
            re.DOTALL,
        )
        snippet_pattern = re.compile(
            r'<td[^>]*class="result-snippet"[^>]*>(.*?)</td>',
            re.DOTALL,
        )

        links = link_pattern.findall(html)
        snippets = snippet_pattern.findall(html)

        for i, (href, title_html) in enumerate(links):
            if len(results) >= num_results:
                break

            title = _strip_html(title_html)
            if not title or title.lower() in ("", "duckduckgo"):
                continue

            url = _clean_ddg_url(href)
            snippet = _strip_html(snippets[i]) if i < len(snippets) else ""

            results.append(f"{len(results) + 1}. **{title}**\n   URL: {url}\n   {snippet}")

        if not results:
            # Try alternate parsing — DDG sometimes uses different markup
            return self._parse_ddg_lite_alt(html, query, num_results)

        header = f"Web search results for: **{query}**\n\n"
        return ToolResult(content=header + "\n\n".join(results))

    def _parse_ddg_lite_alt(self, html: str, query: str, num_results: int) -> ToolResult | None:
        """Alternate parser for DuckDuckGo Lite when primary parsing fails."""
        results: list[str] = []

        # Match any <a> with an http href that isn't a DDG internal link
        link_pattern = re.compile(
            r'<a[^>]*href="(https?://(?!duckduckgo)[^"]*)"[^>]*>(.*?)</a>',
            re.DOTALL,
        )

        seen_urls: set[str] = set()
        for href, title_html in link_pattern.findall(html):
            if len(results) >= num_results:
                break

            title = _strip_html(title_html)
            url = _clean_ddg_url(href)

            # Skip duplicate URLs, ads, and DDG internal links
            if url in seen_urls or not title or len(title) < 3:
                continue
            if "duckduckgo.com" in url or "duck.co" in url:
                continue

            seen_urls.add(url)
            results.append(f"{len(results) + 1}. **{title}**\n   URL: {url}")

        if not results:
            return None

        header = f"Web search results for: **{query}**\n\n"
        return ToolResult(content=header + "\n\n".join(results))

    async def _search_ddg_html(self, query: str, num_results: int) -> ToolResult | None:
        """Fallback: search using DuckDuckGo HTML endpoint."""
        try:
            async with httpx.AsyncClient(
                headers=_HEADERS, timeout=_TIMEOUT, follow_redirects=True
            ) as client:
                resp = await client.get(
                    f"https://html.duckduckgo.com/html/?q={quote(query)}",
                )
                resp.raise_for_status()
                html = resp.text

            results: list[str] = []

            # Parse DuckDuckGo HTML results
            result_pattern = re.compile(
                r'<a[^>]*class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
                re.DOTALL,
            )
            snippet_pattern = re.compile(
                r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
                re.DOTALL,
            )

            links = result_pattern.findall(html)
            snippets = snippet_pattern.findall(html)

            for i, (href, title_html) in enumerate(links):
                if len(results) >= num_results:
                    break

                title = _strip_html(title_html)
                url = _clean_ddg_url(href)
                snippet = _strip_html(snippets[i]) if i < len(snippets) else ""

                if not title:
                    continue

                results.append(
                    f"{len(results) + 1}. **{title}**\n   URL: {url}\n   {snippet}"
                )

            if not results:
                return None

            header = f"Web search results for: **{query}**\n\n"
            return ToolResult(content=header + "\n\n".join(results))

        except Exception:
            return None


class FetchURLTool(Tool):
    """Fetch a web page and extract text content — no Playwright needed."""

    name = "fetch_url"
    description = (
        "Fetch a web page and return its text content. Works for most pages "
        "including documentation, articles, and static sites. "
        "For JavaScript-heavy pages (SPAs), use browse_url instead if available. "
        "No API key or browser required."
    )
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL to fetch.",
            },
        },
        "required": ["url"],
    }

    async def execute(self, url: str, **kw) -> ToolResult:
        try:
            async with httpx.AsyncClient(
                headers=_HEADERS, timeout=_TIMEOUT, follow_redirects=True
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                html = resp.text
                content_type = resp.headers.get("content-type", "")

            # If it's not HTML, return raw content
            if "html" not in content_type.lower():
                text = html[:8000]
                if len(html) > 8000:
                    text += f"\n\n... (truncated, {len(html)} total chars)"
                return ToolResult(content=f"URL: {url}\nContent-Type: {content_type}\n\n{text}")

            # Extract title
            title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
            title = _strip_html(title_match.group(1)) if title_match else "Untitled"

            # Remove noise elements
            for tag in ("script", "style", "nav", "footer", "header", "aside", "iframe", "noscript"):
                html = re.sub(
                    rf"<{tag}[^>]*>.*?</{tag}>",
                    "",
                    html,
                    flags=re.DOTALL | re.IGNORECASE,
                )

            # Also remove HTML comments
            html = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)

            # Extract text
            text = _strip_html(html)

            # Clean up excessive whitespace
            text = re.sub(r"\n{3,}", "\n\n", text)
            text = re.sub(r"[ \t]{2,}", " ", text)
            text = text.strip()

            # Truncate for context window
            max_chars = 8000
            if len(text) > max_chars:
                text = text[:max_chars] + f"\n\n... (truncated, {len(text)} total chars)"

            header = f"Title: {title}\nURL: {url}\n\n"
            return ToolResult(content=header + text)

        except httpx.HTTPStatusError as e:
            return ToolResult(
                error=f"HTTP {e.response.status_code} fetching {url}",
                success=False,
            )
        except httpx.ConnectError:
            return ToolResult(
                error=f"Could not connect to {url}. Check the URL and your network connection.",
                success=False,
            )
        except Exception as e:
            return ToolResult(error=f"Failed to fetch {url}: {str(e)}", success=False)
