"""Authentication and session management for Facebook."""

import json
import asyncio
from pathlib import Path
from typing import Optional, Callable
from datetime import datetime

from .browser import BrowserManager


class AuthManager:
    """Manages Facebook authentication and session persistence."""

    FACEBOOK_URL = "https://www.facebook.com"
    MARKETPLACE_URL = "https://www.facebook.com/marketplace"
    COOKIES_FILE = "fb_cookies.json"

    def __init__(self, browser_manager: BrowserManager, data_dir: Optional[Path] = None):
        self.browser = browser_manager
        self.data_dir = data_dir or Path("data")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.cookies_path = self.data_dir / self.COOKIES_FILE
        self._is_logged_in = False

    @property
    def is_logged_in(self) -> bool:
        """Check if user is currently logged in."""
        return self._is_logged_in

    def _get_cookies_path(self) -> Path:
        """Get the path to the cookies file."""
        return self.cookies_path

    async def save_cookies(self):
        """Save current session cookies to file."""
        cookies = await self.browser.get_cookies()
        cookie_data = {
            'cookies': cookies,
            'saved_at': datetime.now().isoformat(),
        }

        with open(self.cookies_path, 'w') as f:
            json.dump(cookie_data, f, indent=2)

        print(f"Cookies saved to {self.cookies_path}")

    async def load_cookies(self) -> bool:
        """Load cookies from file and apply to browser context."""
        if not self.cookies_path.exists():
            print("No saved cookies found.")
            return False

        try:
            with open(self.cookies_path, 'r') as f:
                cookie_data = json.load(f)

            cookies = cookie_data.get('cookies', [])
            if cookies:
                await self.browser.set_cookies(cookies)
                print(f"Loaded {len(cookies)} cookies from {self.cookies_path}")
                return True
        except Exception as e:
            print(f"Error loading cookies: {e}")

        return False

    async def check_login_status(self) -> bool:
        """Check if the current session is logged into Facebook."""
        page = self.browser.page
        if not page:
            return False

        try:
            # Navigate to Facebook
            await self.browser.navigate(self.FACEBOOK_URL, wait_until='domcontentloaded')
            await asyncio.sleep(2)

            # Check for login indicators
            # If we see the login form, we're not logged in
            login_form = await page.query_selector('input[name="email"]')
            if login_form:
                self._is_logged_in = False
                return False

            # Check for user menu or profile indicators
            user_menu = await page.query_selector('[aria-label="Your profile"]')
            account_menu = await page.query_selector('[aria-label="Account"]')

            if user_menu or account_menu:
                self._is_logged_in = True
                return True

            # Additional check - look for Marketplace link which only appears when logged in
            marketplace_link = await page.query_selector('a[href*="marketplace"]')
            if marketplace_link:
                self._is_logged_in = True
                return True

            self._is_logged_in = False
            return False

        except Exception as e:
            print(f"Error checking login status: {e}")
            self._is_logged_in = False
            return False

    async def login_manual(self, on_status: Optional[Callable[[str], None]] = None) -> bool:
        """
        Open Facebook login page for manual user login.

        Args:
            on_status: Callback function for status updates

        Returns:
            True if login successful, False otherwise
        """
        page = self.browser.page
        if not page:
            if on_status:
                on_status("Browser not started")
            return False

        def status(msg: str):
            print(msg)
            if on_status:
                on_status(msg)

        status("Opening Facebook login page...")
        await self.browser.navigate(self.FACEBOOK_URL, wait_until='domcontentloaded')

        # Check if already logged in
        if await self.check_login_status():
            status("Already logged in!")
            await self.save_cookies()
            return True

        status("Please log in to Facebook in the browser window...")
        status("Waiting for login (timeout: 5 minutes)...")

        # Wait for user to complete login
        max_wait = 300  # 5 minutes
        check_interval = 2  # Check every 2 seconds
        waited = 0

        while waited < max_wait:
            await asyncio.sleep(check_interval)
            waited += check_interval

            # Check if we're now logged in
            current_url = page.url

            # Look for indicators that login is complete
            login_form = await page.query_selector('input[name="email"]')
            if not login_form:
                # Login form is gone, check if we're actually logged in
                if await self.check_login_status():
                    status("Login successful!")
                    await self.save_cookies()
                    return True

            if waited % 30 == 0:
                status(f"Still waiting for login... ({waited}s)")

        status("Login timeout - please try again")
        return False

    async def ensure_logged_in(self, on_status: Optional[Callable[[str], None]] = None) -> bool:
        """
        Ensure user is logged in, attempting to restore session first.

        Args:
            on_status: Callback function for status updates

        Returns:
            True if logged in, False otherwise
        """
        def status(msg: str):
            print(msg)
            if on_status:
                on_status(msg)

        # Try to load saved cookies
        status("Checking for saved session...")
        if await self.load_cookies():
            status("Verifying saved session...")
            if await self.check_login_status():
                status("Session restored successfully!")
                return True
            else:
                status("Saved session expired")

        # Need manual login
        return await self.login_manual(on_status)

    async def logout(self):
        """Clear the current session."""
        self._is_logged_in = False

        # Delete cookies file
        if self.cookies_path.exists():
            self.cookies_path.unlink()
            print("Cookies deleted")

        # Clear browser cookies
        if self.browser.context:
            await self.browser.context.clear_cookies()
            print("Browser cookies cleared")
