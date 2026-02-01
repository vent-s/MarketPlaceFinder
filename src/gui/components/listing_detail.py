"""Listing detail component for viewing full listing information."""

import customtkinter as ctk
from typing import Optional, Callable
import webbrowser

from ..styles import COLORS, FONTS, PADDING, create_button_style
from ...models.listing import Listing


class ListingDetail(ctk.CTkToplevel):
    """Detail view for a single listing."""

    def __init__(
        self,
        parent,
        listing: Listing,
        on_watch: Optional[Callable[[Listing], None]] = None,
        on_contact: Optional[Callable[[Listing], None]] = None,
        on_message: Optional[Callable[[Listing], None]] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.listing = listing
        self.on_watch = on_watch
        self.on_contact = on_contact
        self.on_message = on_message

        self.title(f"Listing: {listing.short_title}")
        self.geometry("500x600")
        self.configure(fg_color=COLORS['bg_dark'])

        # Make modal
        self.transient(parent)
        self.grab_set()

        self._create_widgets()

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _create_widgets(self):
        """Create detail view widgets."""
        # Main scrollable frame
        main_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS['bg_dark']
        )
        main_frame.pack(fill='both', expand=True, padx=PADDING['medium'], pady=PADDING['medium'])

        # Deal badge
        if self.listing.is_good_deal:
            deal_frame = ctk.CTkFrame(
                main_frame,
                fg_color=COLORS['success'],
                corner_radius=8
            )
            deal_frame.pack(fill='x', pady=(0, PADDING['medium']))

            deal_label = ctk.CTkLabel(
                deal_frame,
                text=f"GREAT DEAL! {self.listing.discount_display} Below Average",
                font=FONTS['heading'],
                text_color='white'
            )
            deal_label.pack(pady=PADDING['small'])

        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text=self.listing.title,
            font=FONTS['title'],
            text_color=COLORS['text_primary'],
            wraplength=450,
            justify='left'
        )
        title_label.pack(anchor='w', pady=(0, PADDING['medium']))

        # Price section
        price_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_medium'], corner_radius=8)
        price_frame.pack(fill='x', pady=PADDING['small'])

        price_content = ctk.CTkFrame(price_frame, fg_color='transparent')
        price_content.pack(fill='x', padx=PADDING['medium'], pady=PADDING['medium'])

        price_label = ctk.CTkLabel(
            price_content,
            text=self.listing.price_display,
            font=('Segoe UI', 28, 'bold'),
            text_color=COLORS['success'] if self.listing.is_good_deal else COLORS['text_primary']
        )
        price_label.pack(anchor='w')

        if self.listing.average_price > 0:
            avg_label = ctk.CTkLabel(
                price_content,
                text=f"Average price: ${self.listing.average_price:.2f}",
                font=FONTS['body'],
                text_color=COLORS['text_secondary']
            )
            avg_label.pack(anchor='w')

            if self.listing.discount_percent > 0:
                savings = self.listing.average_price - self.listing.price
                savings_label = ctk.CTkLabel(
                    price_content,
                    text=f"You save: ${savings:.2f} ({self.listing.discount_percent:.0f}%)",
                    font=FONTS['body_bold'],
                    text_color=COLORS['success']
                )
                savings_label.pack(anchor='w')

        # Details section
        details_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_medium'], corner_radius=8)
        details_frame.pack(fill='x', pady=PADDING['small'])

        details_content = ctk.CTkFrame(details_frame, fg_color='transparent')
        details_content.pack(fill='x', padx=PADDING['medium'], pady=PADDING['medium'])

        details_title = ctk.CTkLabel(
            details_content,
            text="Details",
            font=FONTS['heading'],
            text_color=COLORS['text_primary']
        )
        details_title.pack(anchor='w', pady=(0, PADDING['small']))

        # Location
        if self.listing.location:
            self._add_detail_row(details_content, "Location", self.listing.location)

        # Condition
        if self.listing.condition:
            self._add_detail_row(details_content, "Condition", self.listing.condition)

        # Seller
        if self.listing.seller_name:
            self._add_detail_row(details_content, "Seller", self.listing.seller_name)

        # Deal score
        if self.listing.deal_score > 0:
            self._add_detail_row(details_content, "Deal Score", f"{self.listing.deal_score:.0f}/100")

        # Description
        if self.listing.description:
            desc_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_medium'], corner_radius=8)
            desc_frame.pack(fill='x', pady=PADDING['small'])

            desc_content = ctk.CTkFrame(desc_frame, fg_color='transparent')
            desc_content.pack(fill='x', padx=PADDING['medium'], pady=PADDING['medium'])

            desc_title = ctk.CTkLabel(
                desc_content,
                text="Description",
                font=FONTS['heading'],
                text_color=COLORS['text_primary']
            )
            desc_title.pack(anchor='w', pady=(0, PADDING['small']))

            desc_text = ctk.CTkLabel(
                desc_content,
                text=self.listing.description,
                font=FONTS['body'],
                text_color=COLORS['text_secondary'],
                wraplength=420,
                justify='left'
            )
            desc_text.pack(anchor='w')

        # Notes section
        notes_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_medium'], corner_radius=8)
        notes_frame.pack(fill='x', pady=PADDING['small'])

        notes_content = ctk.CTkFrame(notes_frame, fg_color='transparent')
        notes_content.pack(fill='x', padx=PADDING['medium'], pady=PADDING['medium'])

        notes_title = ctk.CTkLabel(
            notes_content,
            text="Your Notes",
            font=FONTS['heading'],
            text_color=COLORS['text_primary']
        )
        notes_title.pack(anchor='w', pady=(0, PADDING['small']))

        self.notes_entry = ctk.CTkTextbox(
            notes_content,
            height=80,
            fg_color=COLORS['bg_light'],
            text_color=COLORS['text_primary'],
            border_color=COLORS['border'],
            border_width=1
        )
        self.notes_entry.pack(fill='x')
        if self.listing.notes:
            self.notes_entry.insert('1.0', self.listing.notes)

        # Action buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color='transparent')
        btn_frame.pack(fill='x', pady=PADDING['large'])

        # Message Seller (primary action)
        message_btn = ctk.CTkButton(
            btn_frame,
            text="Message Seller",
            command=self._message_seller,
            **create_button_style('success'),
            height=44,
            font=FONTS['body_bold']
        )
        message_btn.pack(fill='x', pady=2)

        # Open in browser
        open_btn = ctk.CTkButton(
            btn_frame,
            text="Open in Browser",
            command=self._open_in_browser,
            **create_button_style('primary'),
            height=40
        )
        open_btn.pack(fill='x', pady=2)

        # Watch/Unwatch
        watch_text = "Remove from Watchlist" if self.listing.is_watched else "Add to Watchlist"
        watch_btn = ctk.CTkButton(
            btn_frame,
            text=watch_text,
            command=self._toggle_watch,
            **create_button_style('secondary'),
            height=40
        )
        watch_btn.pack(fill='x', pady=2)

        # Mark as contacted
        contact_text = "Contacted" if self.listing.is_contacted else "Mark as Contacted"
        contact_btn = ctk.CTkButton(
            btn_frame,
            text=contact_text,
            command=self._mark_contacted,
            **create_button_style('secondary'),
            height=40
        )
        contact_btn.pack(fill='x', pady=2)

        # Close button
        close_btn = ctk.CTkButton(
            btn_frame,
            text="Close",
            command=self._close,
            fg_color='transparent',
            hover_color=COLORS['bg_light'],
            text_color=COLORS['text_secondary'],
            height=36
        )
        close_btn.pack(fill='x', pady=(PADDING['medium'], 0))

    def _add_detail_row(self, parent, label: str, value: str):
        """Add a detail row."""
        row = ctk.CTkFrame(parent, fg_color='transparent')
        row.pack(fill='x', pady=2)

        label_widget = ctk.CTkLabel(
            row,
            text=f"{label}:",
            font=FONTS['body_bold'],
            text_color=COLORS['text_secondary'],
            width=100,
            anchor='w'
        )
        label_widget.pack(side='left')

        value_widget = ctk.CTkLabel(
            row,
            text=value,
            font=FONTS['body'],
            text_color=COLORS['text_primary'],
            anchor='w'
        )
        value_widget.pack(side='left', fill='x', expand=True)

    def _message_seller(self):
        """Open message dialog for this listing."""
        if self.on_message:
            self.on_message(self.listing)
        self.destroy()

    def _open_in_browser(self):
        """Open listing in browser."""
        if self.listing.listing_url:
            webbrowser.open(self.listing.listing_url)

    def _toggle_watch(self):
        """Toggle watch status."""
        self.listing.is_watched = not self.listing.is_watched
        if self.on_watch:
            self.on_watch(self.listing)
        self.destroy()

    def _mark_contacted(self):
        """Mark listing as contacted."""
        self.listing.is_contacted = True
        if self.on_contact:
            self.on_contact(self.listing)
        self.destroy()

    def _close(self):
        """Close the detail view."""
        # Save notes
        notes = self.notes_entry.get('1.0', 'end').strip()
        if notes != self.listing.notes:
            self.listing.notes = notes
            if self.on_watch:  # Reuse watch callback for saving
                self.on_watch(self.listing)
        self.destroy()
