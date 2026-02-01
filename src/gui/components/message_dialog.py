"""Message dialog for contacting sellers."""

import customtkinter as ctk
from typing import Optional, Callable, List

from ..styles import COLORS, FONTS, PADDING, create_button_style
from ...models.listing import Listing


# Default message templates
MESSAGE_TEMPLATES = {
    "Standard Inquiry": "Hi! I'm interested in your listing for \"{title}\". Is this still available? Thanks!",
    "Price Inquiry": "Hi! I'm interested in \"{title}\" listed at {price}. Is the price negotiable? Thanks!",
    "Quick Check": "Hi! Is \"{title}\" still available?",
    "Pickup Inquiry": "Hi! I'm interested in \"{title}\". When would be a good time to pick this up? Thanks!",
    "Custom": ""
}


class MessageDialog(ctk.CTkToplevel):
    """Dialog for composing and sending messages to sellers."""

    def __init__(
        self,
        parent,
        listing: Listing,
        on_send: Optional[Callable[[Listing, str], None]] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.listing = listing
        self.on_send = on_send

        self.title(f"Message Seller - {listing.short_title}")
        self.geometry("500x450")
        self.configure(fg_color=COLORS['bg_dark'])

        self.transient(parent)
        self.grab_set()

        self._create_widgets()

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self, fg_color='transparent')
        main_frame.pack(fill='both', expand=True, padx=PADDING['large'], pady=PADDING['large'])

        # Listing info
        info_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_medium'], corner_radius=8)
        info_frame.pack(fill='x', pady=(0, PADDING['medium']))

        info_content = ctk.CTkFrame(info_frame, fg_color='transparent')
        info_content.pack(fill='x', padx=PADDING['medium'], pady=PADDING['medium'])

        title_label = ctk.CTkLabel(
            info_content,
            text=self.listing.short_title,
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        title_label.pack(anchor='w')

        price_label = ctk.CTkLabel(
            info_content,
            text=f"{self.listing.price_display} • {self.listing.location or 'Location N/A'}",
            font=FONTS['small'],
            text_color=COLORS['text_secondary']
        )
        price_label.pack(anchor='w')

        # Template selector
        template_label = ctk.CTkLabel(
            main_frame,
            text="Message Template",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        template_label.pack(anchor='w', pady=(0, PADDING['small']))

        self.template_var = ctk.StringVar(value="Standard Inquiry")
        self.template_menu = ctk.CTkOptionMenu(
            main_frame,
            values=list(MESSAGE_TEMPLATES.keys()),
            variable=self.template_var,
            command=self._on_template_change,
            width=250,
            fg_color=COLORS['bg_light'],
            button_color=COLORS['bg_light'],
            button_hover_color=COLORS['border'],
            dropdown_fg_color=COLORS['bg_medium'],
            dropdown_hover_color=COLORS['bg_light'],
        )
        self.template_menu.pack(anchor='w', pady=(0, PADDING['medium']))

        # Message text
        message_label = ctk.CTkLabel(
            main_frame,
            text="Message",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        message_label.pack(anchor='w', pady=(0, PADDING['small']))

        self.message_text = ctk.CTkTextbox(
            main_frame,
            height=150,
            fg_color=COLORS['bg_light'],
            text_color=COLORS['text_primary'],
            border_color=COLORS['border'],
            border_width=1,
            font=FONTS['body']
        )
        self.message_text.pack(fill='x', pady=(0, PADDING['small']))

        # Load initial template
        self._on_template_change("Standard Inquiry")

        # Character count
        self.char_count = ctk.CTkLabel(
            main_frame,
            text="0 characters",
            font=FONTS['small'],
            text_color=COLORS['text_secondary']
        )
        self.char_count.pack(anchor='e')

        # Bind text change to update char count
        self.message_text.bind('<KeyRelease>', self._update_char_count)

        # Buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color='transparent')
        btn_frame.pack(fill='x', pady=(PADDING['large'], 0))

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancel",
            command=self.destroy,
            fg_color='transparent',
            hover_color=COLORS['bg_light'],
            text_color=COLORS['text_secondary'],
            width=100,
            height=40
        )
        cancel_btn.pack(side='left')

        self.send_btn = ctk.CTkButton(
            btn_frame,
            text="Send Message",
            command=self._send_message,
            **create_button_style('success'),
            width=150,
            height=40,
            font=FONTS['body_bold']
        )
        self.send_btn.pack(side='right')

    def _on_template_change(self, template_name: str):
        """Handle template selection change."""
        template = MESSAGE_TEMPLATES.get(template_name, "")

        if template:
            # Format template with listing details
            formatted = template.format(
                title=self.listing.title,
                price=self.listing.price_display,
                location=self.listing.location or "your area"
            )
            self.message_text.delete('1.0', 'end')
            self.message_text.insert('1.0', formatted)
        else:
            # Custom - clear or keep existing
            pass

        self._update_char_count(None)

    def _update_char_count(self, event):
        """Update character count display."""
        text = self.message_text.get('1.0', 'end').strip()
        count = len(text)
        self.char_count.configure(text=f"{count} characters")

    def _send_message(self):
        """Send the message."""
        message = self.message_text.get('1.0', 'end').strip()

        if not message:
            return

        self.send_btn.configure(text="Sending...", state="disabled")

        if self.on_send:
            self.on_send(self.listing, message)

        self.destroy()

    def get_message(self) -> str:
        """Get the current message text."""
        return self.message_text.get('1.0', 'end').strip()


class BatchMessageDialog(ctk.CTkToplevel):
    """Dialog for sending messages to multiple sellers."""

    def __init__(
        self,
        parent,
        listings: List[Listing],
        on_send: Optional[Callable[[List[Listing], str], None]] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.listings = listings
        self.on_send = on_send

        self.title(f"Message {len(listings)} Sellers")
        self.geometry("550x550")
        self.configure(fg_color=COLORS['bg_dark'])

        self.transient(parent)
        self.grab_set()

        self._create_widgets()

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _create_widgets(self):
        """Create dialog widgets."""
        main_frame = ctk.CTkFrame(self, fg_color='transparent')
        main_frame.pack(fill='both', expand=True, padx=PADDING['large'], pady=PADDING['large'])

        # Header
        header = ctk.CTkLabel(
            main_frame,
            text=f"Send message to {len(self.listings)} sellers",
            font=FONTS['heading'],
            text_color=COLORS['text_primary']
        )
        header.pack(anchor='w', pady=(0, PADDING['medium']))

        # Listings preview
        preview_frame = ctk.CTkFrame(main_frame, fg_color=COLORS['bg_medium'], corner_radius=8)
        preview_frame.pack(fill='x', pady=(0, PADDING['medium']))

        preview_scroll = ctk.CTkScrollableFrame(
            preview_frame,
            height=100,
            fg_color='transparent'
        )
        preview_scroll.pack(fill='x', padx=PADDING['small'], pady=PADDING['small'])

        for listing in self.listings[:10]:  # Show first 10
            item = ctk.CTkLabel(
                preview_scroll,
                text=f"• {listing.short_title} - {listing.price_display}",
                font=FONTS['small'],
                text_color=COLORS['text_secondary'],
                anchor='w'
            )
            item.pack(anchor='w')

        if len(self.listings) > 10:
            more = ctk.CTkLabel(
                preview_scroll,
                text=f"... and {len(self.listings) - 10} more",
                font=FONTS['small'],
                text_color=COLORS['text_secondary']
            )
            more.pack(anchor='w')

        # Template selector
        template_label = ctk.CTkLabel(
            main_frame,
            text="Message Template",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        template_label.pack(anchor='w', pady=(0, PADDING['small']))

        self.template_var = ctk.StringVar(value="Standard Inquiry")
        self.template_menu = ctk.CTkOptionMenu(
            main_frame,
            values=list(MESSAGE_TEMPLATES.keys()),
            variable=self.template_var,
            command=self._on_template_change,
            width=250,
            fg_color=COLORS['bg_light'],
            button_color=COLORS['bg_light'],
            button_hover_color=COLORS['border'],
            dropdown_fg_color=COLORS['bg_medium'],
            dropdown_hover_color=COLORS['bg_light'],
        )
        self.template_menu.pack(anchor='w', pady=(0, PADDING['medium']))

        # Message text
        message_label = ctk.CTkLabel(
            main_frame,
            text="Message (use {title}, {price}, {location} for personalization)",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        message_label.pack(anchor='w', pady=(0, PADDING['small']))

        self.message_text = ctk.CTkTextbox(
            main_frame,
            height=120,
            fg_color=COLORS['bg_light'],
            text_color=COLORS['text_primary'],
            border_color=COLORS['border'],
            border_width=1,
            font=FONTS['body']
        )
        self.message_text.pack(fill='x', pady=(0, PADDING['medium']))

        # Load initial template
        self._on_template_change("Standard Inquiry")

        # Warning
        warning = ctk.CTkLabel(
            main_frame,
            text="⚠️ Messages will be sent with a delay to avoid rate limiting",
            font=FONTS['small'],
            text_color=COLORS['warning']
        )
        warning.pack(anchor='w', pady=(0, PADDING['medium']))

        # Buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color='transparent')
        btn_frame.pack(fill='x', pady=(PADDING['medium'], 0))

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancel",
            command=self.destroy,
            fg_color='transparent',
            hover_color=COLORS['bg_light'],
            text_color=COLORS['text_secondary'],
            width=100,
            height=40
        )
        cancel_btn.pack(side='left')

        self.send_btn = ctk.CTkButton(
            btn_frame,
            text=f"Send to {len(self.listings)} Sellers",
            command=self._send_messages,
            **create_button_style('success'),
            width=200,
            height=40,
            font=FONTS['body_bold']
        )
        self.send_btn.pack(side='right')

    def _on_template_change(self, template_name: str):
        """Handle template selection change."""
        template = MESSAGE_TEMPLATES.get(template_name, "")

        if template:
            self.message_text.delete('1.0', 'end')
            self.message_text.insert('1.0', template)

    def _send_messages(self):
        """Start batch message sending."""
        message_template = self.message_text.get('1.0', 'end').strip()

        if not message_template:
            return

        self.send_btn.configure(text="Starting...", state="disabled")

        if self.on_send:
            self.on_send(self.listings, message_template)

        self.destroy()
