"""Browser manager using Playwright for web browsing and screenshots."""

import asyncio
import base64
from typing import Optional


class BrowserManager:
    """Manages browser automation for web browsing, screenshots, and search."""

    def __init__(self, headless: bool = True, timeout_ms: int = 30000):
        self.headless = headless
        self.timeout_ms = timeout_ms
        self._playwright = None
        self._browser = None

    async def _ensure_browser(self):
        """Lazily start the browser instance."""
        if self._browser is None:
            from playwright.async_api import async_playwright

            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless
            )

    async def browse(self, url: str) -> str:
        """Fetch a URL and extract readable content as Markdown-like text."""
        await self._ensure_browser()
        page = await self._browser.new_page()
        try:
            await page.goto(url, timeout=self.timeout_ms, wait_until="domcontentloaded")
            # Extract readable text content
            content = await page.evaluate(
                """() => {
                // Try to get main content
                const article = document.querySelector('article')
                    || document.querySelector('main')
                    || document.querySelector('[role="main"]');
                const target = article || document.body;

                // Get text with basic structure
                const lines = [];
                const walk = (node) => {
                    if (node.nodeType === Node.TEXT_NODE) {
                        const text = node.textContent.trim();
                        if (text) lines.push(text);
                    } else if (node.nodeType === Node.ELEMENT_NODE) {
                        const tag = node.tagName.toLowerCase();
                        if (['h1','h2','h3','h4','h5','h6'].includes(tag)) {
                            lines.push('\\n' + '#'.repeat(parseInt(tag[1])) + ' ' + node.textContent.trim() + '\\n');
                        } else if (tag === 'p') {
                            lines.push(node.textContent.trim() + '\\n');
                        } else if (tag === 'li') {
                            lines.push('- ' + node.textContent.trim());
                        } else if (tag === 'br') {
                            lines.push('');
                        } else if (tag === 'code' || tag === 'pre') {
                            lines.push('`' + node.textContent + '`');
                        } else {
                            for (const child of node.childNodes) walk(child);
                        }
                    }
                };
                walk(target);
                return lines.join('\\n').replace(/\\n{3,}/g, '\\n\\n').trim();
            }"""
            )
            title = await page.title()
            return f"# {title}\n\n{content}" if content else f"# {title}\n\n[No readable content]"
        except Exception as e:
            return f"Error browsing {url}: {e}"
        finally:
            await page.close()

    async def screenshot(self, url: str) -> bytes:
        """Take a screenshot of a webpage, returns PNG bytes."""
        await self._ensure_browser()
        page = await self._browser.new_page()
        try:
            await page.goto(url, timeout=self.timeout_ms, wait_until="domcontentloaded")
            await page.wait_for_timeout(2000)  # Wait for rendering
            return await page.screenshot(type="png", full_page=False)
        except Exception as e:
            raise RuntimeError(f"Screenshot failed for {url}: {e}")
        finally:
            await page.close()

    async def screenshot_base64(self, url: str) -> str:
        """Take a screenshot and return as base64 string."""
        img_bytes = await self.screenshot(url)
        return base64.b64encode(img_bytes).decode("utf-8")

    async def search(self, query: str, engine: str = "duckduckgo") -> list[dict]:
        """Search the web using DuckDuckGo HTML interface."""
        await self._ensure_browser()
        page = await self._browser.new_page()
        try:
            if engine == "duckduckgo":
                search_url = f"https://html.duckduckgo.com/html/?q={query}"
                await page.goto(search_url, timeout=self.timeout_ms, wait_until="domcontentloaded")

                results = await page.evaluate(
                    """() => {
                    const items = document.querySelectorAll('.result');
                    return Array.from(items).slice(0, 10).map(item => {
                        const titleEl = item.querySelector('.result__title a');
                        const snippetEl = item.querySelector('.result__snippet');
                        const urlEl = item.querySelector('.result__url');
                        return {
                            title: titleEl ? titleEl.textContent.trim() : '',
                            url: urlEl ? urlEl.textContent.trim() : (titleEl ? titleEl.href : ''),
                            snippet: snippetEl ? snippetEl.textContent.trim() : ''
                        };
                    }).filter(r => r.title);
                }"""
                )
                return results
            else:
                return [{"error": f"Unsupported search engine: {engine}"}]
        except Exception as e:
            return [{"error": f"Search failed: {e}"}]
        finally:
            await page.close()

    async def stop(self):
        """Close the browser instance."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
