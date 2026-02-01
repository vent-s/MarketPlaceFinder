"""Main application window for Facebook Marketplace Deal Finder."""

import customtkinter as ctk
import asyncio
import threading
from typing import Optional
from pathlib import Path

from .styles import configure_theme, COLORS, FONTS, PADDING
from .components.search_panel import SearchPanel
from .components.results_list import ResultsList
from .components.listing_detail import ListingDetail
from .components.message_dialog import MessageDialog, BatchMessageDialog
from ..scraper.browser import BrowserManager
from ..scraper.auth import AuthManager
from ..scraper.marketplace import MarketplaceScraper
from ..models.listing import Listing
from ..models.search import SearchQuery
from ..storage.database import Database
from ..analyzer.deals import DealAnalyzer


class MarketplaceApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        configure_theme()

        self.title("Facebook Marketplace Deal Finder")
        self.geometry("1200x800")
        self.minsize(900, 600)
        self.configure(fg_color=COLORS['bg_dark'])

        # Initialize components
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)

        self.db = Database(self.data_dir / "marketplace.db")
        self.analyzer = DealAnalyzer(self.db)

        # Browser components (initialized on first use)
        self.browser: Optional[BrowserManager] = None
        self.auth: Optional[AuthManager] = None
        self.scraper: Optional[MarketplaceScraper] = None

        # Async event loop for browser operations
        self.loop = asyncio.new_event_loop()
        self.async_thread: Optional[threading.Thread] = None

        # Current state
        self.current_listings = []
        self.current_query: Optional[SearchQuery] = None

        self._create_layout()
        self._create_menu()

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _create_layout(self):
        """Create the main application layout."""
        # Main container
        main_container = ctk.CTkFrame(self, fg_color='transparent')
        main_container.pack(fill='both', expand=True, padx=PADDING['medium'], pady=PADDING['medium'])

        # Left panel - Search
        left_panel = ctk.CTkFrame(
            main_container,
            fg_color=COLORS['bg_medium'],
            corner_radius=10,
            width=300
        )
        left_panel.pack(side='left', fill='y', padx=(0, PADDING['medium']))
        left_panel.pack_propagate(False)

        self.search_panel = SearchPanel(
            left_panel,
            on_search=self._on_search,
            on_login=self._on_login
        )
        self.search_panel.pack(fill='both', expand=True)

        # Right panel - Results
        right_panel = ctk.CTkFrame(
            main_container,
            fg_color=COLORS['bg_medium'],
            corner_radius=10
        )
        right_panel.pack(side='left', fill='both', expand=True)

        # Results header
        header = ctk.CTkFrame(right_panel, fg_color='transparent')
        header.pack(fill='x', padx=PADDING['medium'], pady=PADDING['medium'])

        title = ctk.CTkLabel(
            header,
            text="Search Results",
            font=FONTS['heading'],
            text_color=COLORS['text_primary']
        )
        title.pack(side='left')

        # Filter buttons
        btn_frame = ctk.CTkFrame(header, fg_color='transparent')
        btn_frame.pack(side='right')

        self.show_deals_var = ctk.BooleanVar(value=False)
        deals_check = ctk.CTkCheckBox(
            btn_frame,
            text="Deals Only",
            variable=self.show_deals_var,
            command=self._filter_results,
            fg_color=COLORS['success'],
            hover_color=COLORS['success_hover']
        )
        deals_check.pack(side='left', padx=PADDING['small'])

        # Message All Deals button
        msg_all_btn = ctk.CTkButton(
            btn_frame,
            text="Message All Deals",
            width=120,
            height=32,
            fg_color=COLORS['success'],
            hover_color=COLORS['success_hover'],
            command=self._open_batch_message
        )
        msg_all_btn.pack(side='left', padx=PADDING['small'])

        export_btn = ctk.CTkButton(
            btn_frame,
            text="Export",
            width=80,
            height=32,
            fg_color=COLORS['bg_light'],
            hover_color=COLORS['border'],
            command=self._export_results
        )
        export_btn.pack(side='left', padx=PADDING['small'])

        # Results list
        self.results_list = ResultsList(
            right_panel,
            on_listing_click=self._on_listing_click,
            on_watch=self._on_watch_toggle,
            on_message=self._on_message_click
        )
        self.results_list.pack(fill='both', expand=True, padx=PADDING['small'], pady=(0, PADDING['small']))

        # Status bar
        self.status_bar = ctk.CTkFrame(self, fg_color=COLORS['bg_medium'], height=30)
        self.status_bar.pack(fill='x', side='bottom')
        self.status_bar.pack_propagate(False)

        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Ready",
            font=FONTS['small'],
            text_color=COLORS['text_secondary']
        )
        self.status_label.pack(side='left', padx=PADDING['medium'])

    def _create_menu(self):
        """Create application menu."""
        # For simplicity, we'll use buttons in the UI instead of a system menu
        pass

    def _run_async(self, coro):
        """Run an async coroutine from the GUI thread."""
        def run():
            asyncio.set_event_loop(self.loop)
            self.loop.run_until_complete(coro)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    async def _init_browser(self):
        """Initialize browser components."""
        if self.browser is None:
            self.browser = BrowserManager(headless=False, data_dir=self.data_dir)
            await self.browser.start()
            self.auth = AuthManager(self.browser, self.data_dir)
            self.scraper = MarketplaceScraper(self.browser)

    def _update_status(self, message: str):
        """Update status bar message."""
        self.after(0, lambda: self.status_label.configure(text=message))
        print(f"[Status] {message}")

    def _on_login(self):
        """Handle login button click."""
        self.search_panel.set_status("Starting browser...")

        async def do_login():
            try:
                await self._init_browser()
                self._update_status("Waiting for login...")

                success = await self.auth.ensure_logged_in(
                    on_status=lambda msg: self.after(0, lambda m=msg: self.search_panel.set_status(m))
                )

                if success:
                    self.after(0, lambda: self.search_panel.set_logged_in(True))
                    self._update_status("Logged in successfully")
                else:
                    self.after(0, lambda: self.search_panel.set_status("Login failed", error=True))
                    self._update_status("Login failed")

            except Exception as e:
                error_msg = f"Error: {str(e)}"
                self.after(0, lambda: self.search_panel.set_status(error_msg, error=True))
                self._update_status(error_msg)
                print(f"Login error: {e}")

        self._run_async(do_login())

    def _on_search(self, query: SearchQuery):
        """Handle search request."""
        self.current_query = query
        self.search_panel.set_searching(True)
        self.results_list.set_loading(True)
        self._update_status(f"Searching for: {query.keyword}")

        async def do_search():
            try:
                # Ensure browser is initialized
                await self._init_browser()

                # Check if logged in
                if not self.auth.is_logged_in:
                    self._update_status("Checking login status...")
                    if not await self.auth.check_login_status():
                        self.after(0, lambda: self.search_panel.set_status("Please log in first", error=True))
                        self.after(0, lambda: self.search_panel.set_searching(False))
                        self.after(0, lambda: self.results_list.clear())
                        return

                    self.after(0, lambda: self.search_panel.set_logged_in(True))

                # Run search
                max_results = self.search_panel.get_max_results()
                listings = await self.scraper.search(
                    query,
                    max_results=max_results,
                    on_progress=self._update_status
                )

                # Analyze for deals
                self._update_status("Analyzing deals...")
                listings = self.analyzer.analyze_listings(listings, query)

                # Save to database
                search_id = self.db.save_search(query)
                self.db.save_listings(listings, search_id)

                # Update UI
                self.current_listings = listings
                self.after(0, lambda: self._display_results(listings))

                # Print summary to terminal
                self.analyzer.print_summary(listings, query)

                self._update_status(f"Found {len(listings)} listings, {sum(1 for l in listings if l.is_good_deal)} deals")

            except Exception as e:
                error_msg = f"Search error: {str(e)}"
                self._update_status(error_msg)
                print(f"Search error: {e}")
                import traceback
                traceback.print_exc()
            finally:
                self.after(0, lambda: self.search_panel.set_searching(False))

        self._run_async(do_search())

    def _display_results(self, listings):
        """Display search results in the UI."""
        if self.show_deals_var.get():
            listings = [l for l in listings if l.is_good_deal]
        self.results_list.display_listings(listings)

    def _filter_results(self):
        """Filter current results based on UI settings."""
        self._display_results(self.current_listings)

    def _on_listing_click(self, listing: Listing):
        """Handle listing click - show detail view."""
        ListingDetail(
            self,
            listing,
            on_watch=self._on_watch_toggle,
            on_contact=self._on_contact_toggle,
            on_message=self._on_message_click
        )

    def _on_watch_toggle(self, listing: Listing):
        """Handle watch toggle."""
        self.db.update_listing_status(
            listing.id,
            is_watched=listing.is_watched,
            notes=listing.notes
        )
        self._update_status(f"{'Added to' if listing.is_watched else 'Removed from'} watchlist: {listing.short_title}")

    def _on_contact_toggle(self, listing: Listing):
        """Handle contact toggle."""
        self.db.update_listing_status(listing.id, is_contacted=listing.is_contacted)
        self._update_status(f"Marked as contacted: {listing.short_title}")

    def _on_message_click(self, listing: Listing):
        """Handle message button click - show message dialog."""
        MessageDialog(
            self,
            listing,
            on_send=self._send_message
        )

    def _open_batch_message(self):
        """Open batch message dialog for all good deals."""
        deals = [l for l in self.current_listings if l.is_good_deal and not l.is_contacted]

        if not deals:
            self._update_status("No un-contacted deals to message")
            return

        BatchMessageDialog(
            self,
            deals,
            on_send=self._send_batch_messages
        )

    def _send_message(self, listing: Listing, message: str):
        """Send a message to a seller."""
        self._update_status(f"Sending message to seller of: {listing.short_title}")

        async def do_send():
            try:
                # Ensure browser is initialized
                await self._init_browser()

                # Check if logged in
                if not self.auth.is_logged_in:
                    if not await self.auth.check_login_status():
                        self._update_status("Please log in first to send messages")
                        return

                # Send the message
                success = await self.scraper.message_seller(
                    listing,
                    message,
                    on_status=self._update_status
                )

                if success:
                    listing.is_contacted = True
                    self.db.update_listing_status(listing.id, is_contacted=True)
                    self._update_status(f"Message sent to: {listing.short_title}")
                    print(f"[Message Sent] To: {listing.seller_name or 'Seller'}")
                    print(f"[Message Sent] Listing: {listing.title}")
                    print(f"[Message Sent] Message: {message[:100]}...")
                else:
                    self._update_status(f"Failed to send message to: {listing.short_title}")

            except Exception as e:
                error_msg = f"Message error: {str(e)}"
                self._update_status(error_msg)
                print(f"Message error: {e}")

        self._run_async(do_send())

    def _send_batch_messages(self, listings: list, message_template: str):
        """Send messages to multiple sellers."""
        self._update_status(f"Starting batch message to {len(listings)} sellers...")

        async def do_batch():
            try:
                # Ensure browser is initialized
                await self._init_browser()

                # Check if logged in
                if not self.auth.is_logged_in:
                    if not await self.auth.check_login_status():
                        self._update_status("Please log in first to send messages")
                        return

                # Send messages
                results = await self.scraper.message_sellers_batch(
                    listings,
                    message_template,
                    on_progress=lambda msg, cur, total: self._update_status(f"[{cur}/{total}] {msg}"),
                    delay_between=3.0
                )

                # Update database for successful sends
                for listing in results['success']:
                    self.db.update_listing_status(listing.id, is_contacted=True)

                # Print summary
                print(f"\n{'='*60}")
                print("BATCH MESSAGE RESULTS")
                print(f"{'='*60}")
                print(f"Successful: {len(results['success'])}")
                print(f"Failed: {len(results['failed'])}")
                print(f"Errors: {len(results['errors'])}")
                print(f"{'='*60}\n")

                self._update_status(
                    f"Batch complete: {len(results['success'])} sent, {len(results['failed'])} failed"
                )

            except Exception as e:
                error_msg = f"Batch message error: {str(e)}"
                self._update_status(error_msg)
                print(f"Batch message error: {e}")

        self._run_async(do_batch())

    def _export_results(self):
        """Export current results to CSV."""
        if not self.current_listings:
            self._update_status("No results to export")
            return

        import csv
        from datetime import datetime

        filename = f"marketplace_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = self.data_dir / filename

        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Title', 'Price', 'Location', 'Deal Score', 'Discount %',
                    'Is Good Deal', 'URL'
                ])

                for listing in self.current_listings:
                    writer.writerow([
                        listing.title,
                        listing.price,
                        listing.location,
                        f"{listing.deal_score:.0f}",
                        f"{listing.discount_percent:.1f}",
                        'Yes' if listing.is_good_deal else 'No',
                        listing.listing_url
                    ])

            self._update_status(f"Exported to {filename}")
            print(f"Results exported to: {filepath}")

        except Exception as e:
            self._update_status(f"Export error: {e}")
            print(f"Export error: {e}")

    def _on_close(self):
        """Handle window close."""
        async def cleanup():
            if self.browser:
                await self.browser.close()

        if self.browser:
            self._run_async(cleanup())

        # Give time for cleanup
        self.after(500, self.destroy)


def run_app():
    """Run the application."""
    app = MarketplaceApp()
    app.mainloop()


if __name__ == "__main__":
    run_app()
