"""Results list component for displaying marketplace listings."""

import customtkinter as ctk
from typing import List, Optional, Callable
import webbrowser
from PIL import Image
import io
import requests
from concurrent.futures import ThreadPoolExecutor

from ..styles import COLORS, FONTS, PADDING
from ...models.listing import Listing


class ListingCard(ctk.CTkFrame):
    """Individual listing card widget."""

    def __init__(
        self,
        parent,
        listing: Listing,
        on_click: Optional[Callable[[Listing], None]] = None,
        on_watch: Optional[Callable[[Listing], None]] = None,
        on_message: Optional[Callable[[Listing], None]] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS['bg_light'],
            corner_radius=8,
            **kwargs
        )

        self.listing = listing
        self.on_click = on_click
        self.on_watch = on_watch
        self.on_message = on_message

        self._create_widgets()

        # Bind click event
        self.bind("<Button-1>", self._handle_click)

    def _create_widgets(self):
        """Create card widgets."""
        # Main container
        content = ctk.CTkFrame(self, fg_color='transparent')
        content.pack(fill='both', expand=True, padx=PADDING['small'], pady=PADDING['small'])

        # Left side - Image placeholder
        img_frame = ctk.CTkFrame(
            content,
            width=80,
            height=80,
            fg_color=COLORS['bg_medium'],
            corner_radius=6
        )
        img_frame.pack(side='left', padx=(0, PADDING['medium']))
        img_frame.pack_propagate(False)

        self.img_label = ctk.CTkLabel(
            img_frame,
            text="No\nImage",
            font=FONTS['small'],
            text_color=COLORS['text_secondary']
        )
        self.img_label.pack(expand=True)

        # Right side - Details
        details = ctk.CTkFrame(content, fg_color='transparent')
        details.pack(side='left', fill='both', expand=True)

        # Title row
        title_row = ctk.CTkFrame(details, fg_color='transparent')
        title_row.pack(fill='x')

        # Deal badge if applicable
        if self.listing.is_good_deal:
            deal_badge = ctk.CTkLabel(
                title_row,
                text=f"DEAL {self.listing.discount_display}",
                font=FONTS['deal'],
                text_color='white',
                fg_color=COLORS['success'],
                corner_radius=4,
                padx=6,
                pady=2
            )
            deal_badge.pack(side='left', padx=(0, 8))

        title_label = ctk.CTkLabel(
            title_row,
            text=self.listing.short_title,
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary'],
            anchor='w'
        )
        title_label.pack(side='left', fill='x', expand=True)

        # Price row
        price_label = ctk.CTkLabel(
            details,
            text=self.listing.price_display,
            font=FONTS['price'],
            text_color=COLORS['success'] if self.listing.is_good_deal else COLORS['text_primary'],
            anchor='w'
        )
        price_label.pack(anchor='w', pady=(4, 0))

        # Location
        if self.listing.location:
            loc_label = ctk.CTkLabel(
                details,
                text=self.listing.location,
                font=FONTS['small'],
                text_color=COLORS['text_secondary'],
                anchor='w'
            )
            loc_label.pack(anchor='w')

        # Deal score
        if self.listing.deal_score > 0:
            score_text = f"Deal Score: {self.listing.deal_score:.0f}/100"
            if self.listing.average_price > 0:
                score_text += f" | Avg: ${self.listing.average_price:.2f}"

            score_label = ctk.CTkLabel(
                details,
                text=score_text,
                font=FONTS['small'],
                text_color=COLORS['text_secondary'],
                anchor='w'
            )
            score_label.pack(anchor='w')

        # Action buttons
        btn_frame = ctk.CTkFrame(content, fg_color='transparent')
        btn_frame.pack(side='right', padx=PADDING['small'])

        # Message button (primary action)
        msg_btn = ctk.CTkButton(
            btn_frame,
            text="Message",
            width=60,
            height=28,
            font=FONTS['small'],
            fg_color=COLORS['success'],
            hover_color=COLORS['success_hover'],
            command=self._message_seller
        )
        msg_btn.pack(pady=2)

        open_btn = ctk.CTkButton(
            btn_frame,
            text="Open",
            width=60,
            height=28,
            font=FONTS['small'],
            fg_color=COLORS['primary'],
            hover_color=COLORS['primary_hover'],
            command=self._open_listing
        )
        open_btn.pack(pady=2)

        watch_text = "Unwatch" if self.listing.is_watched else "Watch"
        watch_btn = ctk.CTkButton(
            btn_frame,
            text=watch_text,
            width=60,
            height=28,
            font=FONTS['small'],
            fg_color=COLORS['bg_medium'],
            hover_color=COLORS['border'],
            command=self._toggle_watch
        )
        watch_btn.pack(pady=2)

    def _handle_click(self, event):
        """Handle card click."""
        if self.on_click:
            self.on_click(self.listing)

    def _message_seller(self):
        """Open message dialog for this listing."""
        if self.on_message:
            self.on_message(self.listing)

    def _open_listing(self):
        """Open listing in browser."""
        if self.listing.listing_url:
            webbrowser.open(self.listing.listing_url)

    def _toggle_watch(self):
        """Toggle watch status."""
        if self.on_watch:
            self.on_watch(self.listing)

    def load_image(self, image_data: bytes):
        """Load image data into the card."""
        try:
            img = Image.open(io.BytesIO(image_data))
            img = img.resize((80, 80), Image.Resampling.LANCZOS)
            ctk_image = ctk.CTkImage(img, size=(80, 80))
            self.img_label.configure(image=ctk_image, text="")
            self.img_label._image = ctk_image  # Keep reference
        except Exception as e:
            print(f"Error loading image: {e}")


class ResultsList(ctk.CTkScrollableFrame):
    """Scrollable list of search results."""

    def __init__(
        self,
        parent,
        on_listing_click: Optional[Callable[[Listing], None]] = None,
        on_watch: Optional[Callable[[Listing], None]] = None,
        on_message: Optional[Callable[[Listing], None]] = None,
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS['bg_dark'],
            **kwargs
        )

        self.on_listing_click = on_listing_click
        self.on_watch = on_watch
        self.on_message = on_message
        self.cards: List[ListingCard] = []
        self.executor = ThreadPoolExecutor(max_workers=5)

        self._create_header()

    def _create_header(self):
        """Create the results header."""
        self.header = ctk.CTkFrame(self, fg_color='transparent')
        self.header.pack(fill='x', pady=PADDING['small'])

        self.results_label = ctk.CTkLabel(
            self.header,
            text="Search results will appear here",
            font=FONTS['body'],
            text_color=COLORS['text_secondary']
        )
        self.results_label.pack(side='left')

        self.deals_label = ctk.CTkLabel(
            self.header,
            text="",
            font=FONTS['body_bold'],
            text_color=COLORS['success']
        )
        self.deals_label.pack(side='right')

    def clear(self):
        """Clear all results."""
        for card in self.cards:
            card.destroy()
        self.cards.clear()
        self.results_label.configure(text="Search results will appear here")
        self.deals_label.configure(text="")

    def set_loading(self, loading: bool):
        """Show loading state."""
        if loading:
            self.clear()
            self.results_label.configure(text="Searching...")

    def display_listings(self, listings: List[Listing]):
        """Display a list of listings."""
        self.clear()

        if not listings:
            self.results_label.configure(text="No results found")
            return

        # Update header
        deals_count = sum(1 for l in listings if l.is_good_deal)
        self.results_label.configure(text=f"Found {len(listings)} listings")
        if deals_count > 0:
            self.deals_label.configure(text=f"{deals_count} deals!")

        # Create cards - show deals first
        sorted_listings = sorted(listings, key=lambda l: (not l.is_good_deal, -l.deal_score))

        for listing in sorted_listings:
            card = ListingCard(
                self,
                listing,
                on_click=self.on_listing_click,
                on_watch=self._handle_watch,
                on_message=self.on_message
            )
            card.pack(fill='x', pady=PADDING['small'], padx=PADDING['small'])
            self.cards.append(card)

            # Load images asynchronously
            if listing.image_url:
                self.executor.submit(self._load_card_image, card, listing.image_url)

    def _load_card_image(self, card: ListingCard, url: str):
        """Load image for a card in background thread."""
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                # Schedule image update on main thread
                card.after(0, lambda: card.load_image(response.content))
        except Exception as e:
            print(f"Error loading image from {url}: {e}")

    def _handle_watch(self, listing: Listing):
        """Handle watch toggle."""
        listing.is_watched = not listing.is_watched
        if self.on_watch:
            self.on_watch(listing)
        # Refresh the card display
        self.display_listings([c.listing for c in self.cards])

    def get_summary_text(self, listings: List[Listing]) -> str:
        """Generate summary text for terminal output."""
        if not listings:
            return "No results found"

        lines = [
            f"\n{'='*60}",
            f"RESULTS SUMMARY",
            f"{'='*60}",
            f"Total: {len(listings)} listings",
        ]

        deals = [l for l in listings if l.is_good_deal]
        if deals:
            lines.append(f"Deals: {len(deals)} items below average price")
            lines.append("\nTOP DEALS:")
            for i, deal in enumerate(sorted(deals, key=lambda l: l.discount_percent, reverse=True)[:5], 1):
                lines.append(f"  {i}. {deal.short_title}")
                lines.append(f"     {deal.price_display} ({deal.discount_display})")

        priced = [l for l in listings if l.price > 0]
        if priced:
            prices = [l.price for l in priced]
            lines.append(f"\nPrice Range: ${min(prices):.2f} - ${max(prices):.2f}")
            lines.append(f"Average: ${sum(prices)/len(prices):.2f}")

        lines.append(f"{'='*60}\n")
        return "\n".join(lines)
