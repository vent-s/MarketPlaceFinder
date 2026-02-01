"""Facebook Marketplace scraper."""

import re
import asyncio
from typing import List, Optional, Callable
from datetime import datetime

from .browser import BrowserManager
from ..models.listing import Listing
from ..models.search import SearchQuery


class MarketplaceScraper:
    """Scrapes Facebook Marketplace listings."""

    MARKETPLACE_BASE = "https://www.facebook.com/marketplace"

    def __init__(self, browser_manager: BrowserManager):
        self.browser = browser_manager

    async def search(
        self,
        query: SearchQuery,
        max_results: int = 50,
        on_progress: Optional[Callable[[str], None]] = None
    ) -> List[Listing]:
        """
        Search marketplace for listings matching the query.

        Args:
            query: Search query with filters
            max_results: Maximum number of results to return
            on_progress: Callback for progress updates

        Returns:
            List of Listing objects
        """
        page = self.browser.page
        if not page:
            raise RuntimeError("Browser not started")

        def progress(msg: str):
            print(msg)
            if on_progress:
                on_progress(msg)

        # Build and navigate to search URL
        url = query.build_url(self.MARKETPLACE_BASE)
        progress(f"Searching: {query.keyword}")
        progress(f"URL: {url}")

        await self.browser.navigate(url, wait_until='domcontentloaded')
        await asyncio.sleep(2)  # Wait for dynamic content

        # Scroll to load more results
        scroll_times = min(max_results // 10, 5)  # Don't scroll too much
        progress(f"Loading results (scrolling {scroll_times} times)...")

        for i in range(scroll_times):
            await self.browser.scroll_page(times=1, delay=1.5)
            progress(f"Scroll {i + 1}/{scroll_times}")

        # Extract listings
        progress("Extracting listings...")
        listings = await self._extract_listings(page, max_results)
        progress(f"Found {len(listings)} listings")

        # Update query last run time
        query.last_run = datetime.now()

        return listings

    async def _extract_listings(self, page, max_results: int) -> List[Listing]:
        """Extract listing data from the current page."""
        listings = []

        try:
            # Facebook Marketplace uses various selectors - try multiple approaches
            # Look for listing cards in the search results

            # Get all links that look like marketplace item links
            listing_elements = await page.query_selector_all('a[href*="/marketplace/item/"]')

            seen_ids = set()
            for element in listing_elements[:max_results * 2]:  # Get extra to filter duplicates
                try:
                    href = await element.get_attribute('href')
                    if not href:
                        continue

                    # Extract listing ID from URL
                    match = re.search(r'/marketplace/item/(\d+)', href)
                    if not match:
                        continue

                    listing_id = match.group(1)
                    if listing_id in seen_ids:
                        continue
                    seen_ids.add(listing_id)

                    # Try to find the parent card element
                    card = element

                    # Extract data from the card
                    listing_data = await self._extract_card_data(card, listing_id, href)
                    if listing_data:
                        listings.append(listing_data)

                    if len(listings) >= max_results:
                        break

                except Exception as e:
                    print(f"Error extracting listing: {e}")
                    continue

        except Exception as e:
            print(f"Error in listing extraction: {e}")

        return listings

    async def _extract_card_data(self, card, listing_id: str, href: str) -> Optional[Listing]:
        """Extract data from a listing card element."""
        try:
            # Get the card's text content
            text_content = await card.inner_text()
            lines = [line.strip() for line in text_content.split('\n') if line.strip()]

            # Parse price (usually has $ sign)
            price = 0.0
            title = ""
            location = ""

            for line in lines:
                # Look for price
                price_match = re.search(r'\$[\d,]+(?:\.\d{2})?', line)
                if price_match and price == 0.0:
                    price_str = price_match.group().replace('$', '').replace(',', '')
                    try:
                        price = float(price_str)
                    except ValueError:
                        pass
                    continue

                # Check for "Free" listings
                if line.lower() == 'free' and price == 0.0:
                    price = 0.0
                    continue

                # Title is usually one of the longer lines
                if not title and len(line) > 5 and not line.startswith('$'):
                    title = line

                # Location often contains city/state patterns
                if not location and (',' in line or re.search(r'\d{5}', line)):
                    location = line

            # Try to get image
            image_url = ""
            try:
                img = await card.query_selector('img')
                if img:
                    image_url = await img.get_attribute('src') or ""
            except Exception:
                pass

            if not title:
                title = f"Listing {listing_id}"

            # Build full listing URL
            listing_url = href
            if not listing_url.startswith('http'):
                listing_url = f"https://www.facebook.com{href}"

            return Listing(
                id=listing_id,
                title=title,
                price=price,
                location=location,
                image_url=image_url,
                listing_url=listing_url,
            )

        except Exception as e:
            print(f"Error parsing card data: {e}")
            return None

    async def get_listing_details(self, listing: Listing) -> Listing:
        """
        Fetch detailed information for a specific listing.

        Args:
            listing: Listing with URL to fetch details for

        Returns:
            Updated listing with more details
        """
        page = self.browser.page
        if not page:
            return listing

        try:
            await self.browser.navigate(listing.listing_url, wait_until='domcontentloaded')
            await asyncio.sleep(2)

            # Extract description
            try:
                # Look for description section
                desc_elements = await page.query_selector_all('span')
                for elem in desc_elements:
                    text = await elem.inner_text()
                    if len(text) > 100:  # Descriptions are usually longer
                        listing.description = text[:500]  # Limit length
                        break
            except Exception:
                pass

            # Extract seller info
            try:
                seller_elem = await page.query_selector('a[href*="/marketplace/profile/"]')
                if seller_elem:
                    seller_text = await seller_elem.inner_text()
                    listing.seller_name = seller_text.strip()

                    seller_href = await seller_elem.get_attribute('href')
                    if seller_href:
                        match = re.search(r'/marketplace/profile/(\d+)', seller_href)
                        if match:
                            listing.seller_id = match.group(1)
            except Exception:
                pass

            # Extract condition if available
            try:
                page_text = await page.inner_text('body')
                conditions = ['New', 'Used - Like New', 'Used - Good', 'Used - Fair']
                for cond in conditions:
                    if cond in page_text:
                        listing.condition = cond
                        break
            except Exception:
                pass

        except Exception as e:
            print(f"Error fetching listing details: {e}")

        return listing

    async def open_listing_in_browser(self, listing: Listing):
        """Open a listing in the browser for the user to view."""
        if self.browser.page:
            await self.browser.navigate(listing.listing_url, wait_until='domcontentloaded')

    async def message_seller(
        self,
        listing: Listing,
        message: str,
        on_status: Optional[Callable[[str], None]] = None
    ) -> bool:
        """
        Send a message to the seller of a listing.

        Args:
            listing: The listing whose seller to message
            message: The message text to send
            on_status: Optional callback for status updates

        Returns:
            True if message was sent successfully, False otherwise
        """
        page = self.browser.page
        if not page:
            raise RuntimeError("Browser not started")

        def status(msg: str):
            print(f"[Message] {msg}")
            if on_status:
                on_status(msg)

        try:
            # Navigate to listing page if not already there
            current_url = page.url
            if listing.id not in current_url:
                status(f"Opening listing: {listing.short_title}")
                await self.browser.navigate(listing.listing_url, wait_until='domcontentloaded')
                await asyncio.sleep(2)

            # Find and click the message/send message button
            status("Looking for message button...")

            # Try multiple selectors for the message button
            message_btn_selectors = [
                'div[aria-label="Message Seller"]',
                'div[aria-label="Send Message"]',
                'div[aria-label="Message"]',
                'span:has-text("Message")',
                'div[role="button"]:has-text("Message")',
                'a[href*="/marketplace/item/"][href*="message"]',
            ]

            message_btn = None
            for selector in message_btn_selectors:
                try:
                    message_btn = await page.query_selector(selector)
                    if message_btn:
                        break
                except Exception:
                    continue

            # Fallback: look for any button containing "Message" text
            if not message_btn:
                buttons = await page.query_selector_all('div[role="button"]')
                for btn in buttons:
                    try:
                        text = await btn.inner_text()
                        if 'message' in text.lower() and 'send' not in text.lower():
                            message_btn = btn
                            break
                    except Exception:
                        continue

            if not message_btn:
                status("Could not find message button")
                return False

            # Click the message button
            status("Clicking message button...")
            await message_btn.click()
            await asyncio.sleep(2)

            # Find the message input field
            status("Finding message input...")

            input_selectors = [
                'div[aria-label="Message"][role="textbox"]',
                'div[contenteditable="true"][role="textbox"]',
                'div[data-lexical-editor="true"]',
                'textarea[placeholder*="message" i]',
                'div[aria-placeholder*="message" i]',
            ]

            message_input = None
            for selector in input_selectors:
                try:
                    message_input = await page.wait_for_selector(selector, timeout=5000)
                    if message_input:
                        break
                except Exception:
                    continue

            if not message_input:
                status("Could not find message input field")
                return False

            # Type the message
            status("Typing message...")
            await message_input.click()
            await asyncio.sleep(0.3)

            # Clear any existing text and type new message
            await message_input.fill('')
            await page.keyboard.type(message, delay=30)  # Human-like typing speed
            await asyncio.sleep(0.5)

            # Find and click send button
            status("Sending message...")

            send_btn_selectors = [
                'div[aria-label="Send"]',
                'div[aria-label="Send message"]',
                'div[role="button"][aria-label*="Send"]',
                'form button[type="submit"]',
            ]

            send_btn = None
            for selector in send_btn_selectors:
                try:
                    send_btn = await page.query_selector(selector)
                    if send_btn:
                        break
                except Exception:
                    continue

            # Fallback: Press Enter to send
            if send_btn:
                await send_btn.click()
            else:
                status("Using Enter key to send...")
                await page.keyboard.press('Enter')

            await asyncio.sleep(1)
            status("Message sent successfully!")
            return True

        except Exception as e:
            status(f"Error sending message: {e}")
            return False

    async def message_sellers_batch(
        self,
        listings: List[Listing],
        message_template: str,
        on_progress: Optional[Callable[[str, int, int], None]] = None,
        delay_between: float = 3.0
    ) -> dict:
        """
        Send messages to multiple sellers efficiently.

        Args:
            listings: List of listings to message sellers for
            message_template: Message template. Use {title} and {price} for substitution
            on_progress: Callback(status, current, total) for progress updates
            delay_between: Seconds to wait between messages (avoid rate limiting)

        Returns:
            Dict with 'success', 'failed', and 'errors' lists
        """
        results = {
            'success': [],
            'failed': [],
            'errors': []
        }

        total = len(listings)

        def progress(msg: str, current: int):
            print(f"[Batch {current}/{total}] {msg}")
            if on_progress:
                on_progress(msg, current, total)

        for i, listing in enumerate(listings, 1):
            try:
                # Format message with listing details
                message = message_template.format(
                    title=listing.title,
                    price=listing.price_display,
                    location=listing.location or "your area"
                )

                progress(f"Messaging seller for: {listing.short_title}", i)

                success = await self.message_seller(
                    listing,
                    message,
                    on_status=lambda msg: progress(msg, i)
                )

                if success:
                    results['success'].append(listing)
                    listing.is_contacted = True
                else:
                    results['failed'].append(listing)

                # Delay between messages to avoid rate limiting
                if i < total:
                    progress(f"Waiting {delay_between}s before next message...", i)
                    await asyncio.sleep(delay_between)

            except Exception as e:
                results['errors'].append((listing, str(e)))
                progress(f"Error: {e}", i)

        progress(f"Complete: {len(results['success'])} sent, {len(results['failed'])} failed", total)
        return results

    def generate_message(
        self,
        listing: Listing,
        template: Optional[str] = None,
        include_greeting: bool = True
    ) -> str:
        """
        Generate a personalized message for a listing.

        Args:
            listing: The listing to generate message for
            template: Optional custom template
            include_greeting: Whether to include a greeting

        Returns:
            Formatted message string
        """
        if template:
            return template.format(
                title=listing.title,
                price=listing.price_display,
                location=listing.location or "your area"
            )

        # Default message template
        parts = []

        if include_greeting:
            parts.append("Hi!")

        parts.append(f"I'm interested in your listing for \"{listing.title}\".")

        if listing.price > 0:
            parts.append(f"Is the price of {listing.price_display} still available?")
        else:
            parts.append("Is this still available?")

        parts.append("Thanks!")

        return " ".join(parts)
