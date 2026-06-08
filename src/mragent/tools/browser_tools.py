"""Browser tools — web browsing without search APIs using Playwright."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from mragent.tools.base import Tool, ToolResult


def _check_playwright():
    """Check if Playwright is available."""
    try:
        from playwright.async_api import async_playwright  # noqa: F401
        return True
    except ImportError:
        return False


class BrowseURLTool(Tool):
    """Fetch and parse a web page."""

    name = "browse_url"
    description = (
        "Fetch a web page and return its content as clean text. "
        "Use this to read documentation, articles, or any web content. "
        "Requires the browser extra: pip install mragent[browser]"
    )
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL to fetch.",
            },
            "selector": {
                "type": "string",
                "description": "Optional CSS selector to wait for before extracting content.",
            },
        },
        "required": ["url"],
    }

    async def execute(self, url: str, selector: str = "", **kw) -> ToolResult:
        if not _check_playwright():
            return ToolResult(
                error="Browser tools require Playwright. Install with: pip install mragent[browser]",
                success=False,
            )

        try:
            from playwright.async_api import async_playwright
            from bs4 import BeautifulSoup

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(
                    user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                )

                await page.goto(url, wait_until="networkidle", timeout=30000)

                if selector:
                    try:
                        await page.wait_for_selector(selector, timeout=10000)
                    except Exception:
                        pass

                html = await page.content()
                title = await page.title()
                await browser.close()

            # Parse with BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")

            # Remove noise elements
            for tag in soup(["script", "style", "nav", "footer", "header", "aside", "iframe", "noscript"]):
                tag.decompose()

            # Extract text content
            text = soup.get_text(separator="\n", strip=True)

            # Clean up whitespace
            text = re.sub(r"\n{3,}", "\n\n", text)
            text = re.sub(r"[ \t]{2,}", " ", text)

            # Truncate for context window
            max_chars = 8000
            if len(text) > max_chars:
                text = text[:max_chars] + f"\n\n... (truncated, {len(text)} total chars)"

            header = f"Title: {title}\nURL: {url}\n\n"
            return ToolResult(content=header + text)

        except Exception as e:
            return ToolResult(error=f"Failed to browse {url}: {str(e)}", success=False)


class BrowseSearchTool(Tool):
    """Search the web using DuckDuckGo HTML (no API key needed)."""

    name = "browse_search"
    description = (
        "Search the web using DuckDuckGo and return results. "
        "No API key needed. Returns titles, URLs, and snippets. "
        "Requires the browser extra: pip install mragent[browser]"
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
        if not _check_playwright():
            return ToolResult(
                error="Browser tools require Playwright. Install with: pip install mragent[browser]",
                success=False,
            )

        try:
            from playwright.async_api import async_playwright
            from bs4 import BeautifulSoup

            num_results = min(num_results, 10)
            search_url = f"https://html.duckduckgo.com/html/?q={quote(query)}"

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(
                    user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                )

                await page.goto(search_url, wait_until="domcontentloaded", timeout=15000)
                html = await page.content()
                await browser.close()

            soup = BeautifulSoup(html, "html.parser")
            results = []

            # Parse DuckDuckGo HTML results
            for result_div in soup.select(".result"):
                if len(results) >= num_results:
                    break

                title_elem = result_div.select_one(".result__a")
                snippet_elem = result_div.select_one(".result__snippet")
                url_elem = result_div.select_one(".result__url")

                if title_elem:
                    title = title_elem.get_text(strip=True)
                    href = title_elem.get("href", "")
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                    display_url = url_elem.get_text(strip=True) if url_elem else href

                    results.append(f"**{title}**\n  URL: {display_url}\n  {snippet}")

            if not results:
                return ToolResult(content=f"No results found for: {query}")

            header = f"Search results for: {query}\n\n"
            return ToolResult(content=header + "\n\n".join(results))

        except Exception as e:
            return ToolResult(error=f"Search failed: {str(e)}", success=False)
