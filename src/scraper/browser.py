"""Playwright browser management for Facebook Marketplace scraping."""

import asyncio
from pathlib import Path
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright


class BrowserManager:
    """Manages Playwright browser instance for scraping."""

    def __init__(self, headless: bool = False, data_dir: Optional[Path] = None):
        self.headless = headless
        self.data_dir = data_dir or Path("data")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None

    @property
    def page(self) -> Optional[Page]:
        """Get the current page."""
        return self._page

    @property
    def context(self) -> Optional[BrowserContext]:
        """Get the current browser context."""
        return self._context

    async def start(self) -> Page:
        """Start the browser and return the main page."""
        self._playwright = await async_playwright().start()

        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-dev-shm-usage',
            ]
        )

        # Create context with persistent storage for cookies
        self._context = await self._browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
        )

        # Set extra headers to appear more like a real browser
        await self._context.set_extra_http_headers({
            'Accept-Language': 'en-US,en;q=0.9',
        })

        self._page = await self._context.new_page()

        # Add stealth scripts to avoid detection
        await self._page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        return self._page

    async def close(self):
        """Close the browser and cleanup resources."""
        if self._page:
            await self._page.close()
            self._page = None
        if self._context:
            await self._context.close()
            self._context = None
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    async def navigate(self, url: str, wait_until: str = 'networkidle') -> bool:
        """Navigate to a URL and wait for the page to load."""
        if not self._page:
            raise RuntimeError("Browser not started. Call start() first.")

        try:
            await self._page.goto(url, wait_until=wait_until, timeout=30000)
            return True
        except Exception as e:
            print(f"Navigation error: {e}")
            return False

    async def wait_for_selector(self, selector: str, timeout: int = 10000) -> bool:
        """Wait for a selector to appear on the page."""
        if not self._page:
            return False

        try:
            await self._page.wait_for_selector(selector, timeout=timeout)
            return True
        except Exception:
            return False

    async def scroll_page(self, times: int = 3, delay: float = 1.0):
        """Scroll the page to load more content."""
        if not self._page:
            return

        for _ in range(times):
            await self._page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(delay)

    async def get_cookies(self) -> list:
        """Get all cookies from the current context."""
        if not self._context:
            return []
        return await self._context.cookies()

    async def set_cookies(self, cookies: list):
        """Set cookies on the current context."""
        if not self._context:
            return
        await self._context.add_cookies(cookies)

    async def screenshot(self, path: str):
        """Take a screenshot of the current page."""
        if self._page:
            await self._page.screenshot(path=path)
