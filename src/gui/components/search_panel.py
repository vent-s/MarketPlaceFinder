"""Search panel component for entering search criteria."""

import customtkinter as ctk
from typing import Optional, Callable

from ..styles import COLORS, FONTS, PADDING, create_button_style, create_entry_style
from ...models.search import SearchQuery


class SearchPanel(ctk.CTkFrame):
    """Panel for entering search criteria and filters."""

    def __init__(
        self,
        parent,
        on_search: Optional[Callable[[SearchQuery], None]] = None,
        on_login: Optional[Callable[[], None]] = None,
        **kwargs
    ):
        super().__init__(parent, fg_color=COLORS['bg_medium'], **kwargs)

        self.on_search = on_search
        self.on_login = on_login

        self._create_widgets()

    def _create_widgets(self):
        """Create the search panel widgets."""
        # Title
        title = ctk.CTkLabel(
            self,
            text="Marketplace Search",
            font=FONTS['heading'],
            text_color=COLORS['text_primary']
        )
        title.pack(pady=(PADDING['medium'], PADDING['large']), padx=PADDING['medium'])

        # Login button
        self.login_btn = ctk.CTkButton(
            self,
            text="Login to Facebook",
            command=self._on_login_click,
            **create_button_style('primary'),
            width=200,
            height=36
        )
        self.login_btn.pack(pady=PADDING['small'], padx=PADDING['medium'])

        # Status label
        self.status_label = ctk.CTkLabel(
            self,
            text="Not logged in",
            font=FONTS['small'],
            text_color=COLORS['text_secondary']
        )
        self.status_label.pack(pady=PADDING['small'])

        # Separator
        sep = ctk.CTkFrame(self, height=1, fg_color=COLORS['border'])
        sep.pack(fill='x', pady=PADDING['medium'], padx=PADDING['medium'])

        # Search keyword
        keyword_label = ctk.CTkLabel(
            self,
            text="Search Keywords",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        keyword_label.pack(anchor='w', padx=PADDING['medium'])

        self.keyword_entry = ctk.CTkEntry(
            self,
            placeholder_text="e.g., iPhone 14, Gaming Chair",
            width=250,
            height=36,
            **create_entry_style()
        )
        self.keyword_entry.pack(pady=PADDING['small'], padx=PADDING['medium'])

        # Price range frame
        price_frame = ctk.CTkFrame(self, fg_color='transparent')
        price_frame.pack(fill='x', pady=PADDING['small'], padx=PADDING['medium'])

        price_label = ctk.CTkLabel(
            price_frame,
            text="Price Range ($)",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        price_label.pack(anchor='w')

        price_inputs = ctk.CTkFrame(price_frame, fg_color='transparent')
        price_inputs.pack(fill='x', pady=PADDING['small'])

        self.min_price_entry = ctk.CTkEntry(
            price_inputs,
            placeholder_text="Min",
            width=100,
            height=32,
            **create_entry_style()
        )
        self.min_price_entry.pack(side='left')

        dash_label = ctk.CTkLabel(
            price_inputs,
            text=" - ",
            text_color=COLORS['text_secondary']
        )
        dash_label.pack(side='left', padx=5)

        self.max_price_entry = ctk.CTkEntry(
            price_inputs,
            placeholder_text="Max",
            width=100,
            height=32,
            **create_entry_style()
        )
        self.max_price_entry.pack(side='left')

        # Location
        location_label = ctk.CTkLabel(
            self,
            text="Location (optional)",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        location_label.pack(anchor='w', padx=PADDING['medium'], pady=(PADDING['medium'], 0))

        self.location_entry = ctk.CTkEntry(
            self,
            placeholder_text="City or ZIP code",
            width=250,
            height=32,
            **create_entry_style()
        )
        self.location_entry.pack(pady=PADDING['small'], padx=PADDING['medium'])

        # Sort by
        sort_label = ctk.CTkLabel(
            self,
            text="Sort By",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        sort_label.pack(anchor='w', padx=PADDING['medium'], pady=(PADDING['medium'], 0))

        self.sort_var = ctk.StringVar(value="best_match")
        self.sort_menu = ctk.CTkOptionMenu(
            self,
            values=["Best Match", "Price: Low to High", "Price: High to Low", "Date: Newest"],
            variable=self.sort_var,
            width=200,
            fg_color=COLORS['bg_light'],
            button_color=COLORS['bg_light'],
            button_hover_color=COLORS['border'],
            dropdown_fg_color=COLORS['bg_medium'],
            dropdown_hover_color=COLORS['bg_light'],
        )
        self.sort_menu.pack(pady=PADDING['small'], padx=PADDING['medium'])

        # Deal threshold
        threshold_label = ctk.CTkLabel(
            self,
            text="Deal Threshold (%)",
            font=FONTS['body_bold'],
            text_color=COLORS['text_primary']
        )
        threshold_label.pack(anchor='w', padx=PADDING['medium'], pady=(PADDING['medium'], 0))

        threshold_frame = ctk.CTkFrame(self, fg_color='transparent')
        threshold_frame.pack(fill='x', padx=PADDING['medium'])

        self.threshold_slider = ctk.CTkSlider(
            threshold_frame,
            from_=5,
            to=50,
            number_of_steps=9,
            width=180,
            progress_color=COLORS['success'],
            button_color=COLORS['success'],
            button_hover_color=COLORS['success_hover'],
        )
        self.threshold_slider.set(20)
        self.threshold_slider.pack(side='left')

        self.threshold_value = ctk.CTkLabel(
            threshold_frame,
            text="20%",
            font=FONTS['small'],
            text_color=COLORS['text_secondary'],
            width=40
        )
        self.threshold_value.pack(side='left', padx=5)
        self.threshold_slider.configure(command=self._update_threshold_label)

        # Search button
        self.search_btn = ctk.CTkButton(
            self,
            text="Search Marketplace",
            command=self._on_search_click,
            **create_button_style('success'),
            width=200,
            height=40,
            font=FONTS['body_bold']
        )
        self.search_btn.pack(pady=PADDING['large'], padx=PADDING['medium'])

        # Max results
        results_frame = ctk.CTkFrame(self, fg_color='transparent')
        results_frame.pack(fill='x', padx=PADDING['medium'])

        results_label = ctk.CTkLabel(
            results_frame,
            text="Max Results:",
            font=FONTS['small'],
            text_color=COLORS['text_secondary']
        )
        results_label.pack(side='left')

        self.max_results_entry = ctk.CTkEntry(
            results_frame,
            width=60,
            height=28,
            **create_entry_style()
        )
        self.max_results_entry.insert(0, "50")
        self.max_results_entry.pack(side='left', padx=5)

    def _update_threshold_label(self, value):
        """Update the threshold value label."""
        self.threshold_value.configure(text=f"{int(value)}%")

    def _on_login_click(self):
        """Handle login button click."""
        if self.on_login:
            self.on_login()

    def _on_search_click(self):
        """Handle search button click."""
        if not self.on_search:
            return

        # Build search query
        keyword = self.keyword_entry.get().strip()
        if not keyword:
            self.set_status("Please enter a search keyword", error=True)
            return

        # Parse price range
        min_price = None
        max_price = None
        try:
            min_val = self.min_price_entry.get().strip()
            if min_val:
                min_price = float(min_val)
        except ValueError:
            pass

        try:
            max_val = self.max_price_entry.get().strip()
            if max_val:
                max_price = float(max_val)
        except ValueError:
            pass

        # Map sort value
        sort_map = {
            "Best Match": "best_match",
            "Price: Low to High": "price_low",
            "Price: High to Low": "price_high",
            "Date: Newest": "date_new",
        }
        sort_by = sort_map.get(self.sort_var.get(), "best_match")

        query = SearchQuery(
            keyword=keyword,
            min_price=min_price,
            max_price=max_price,
            location=self.location_entry.get().strip(),
            sort_by=sort_by,
            deal_threshold_percent=self.threshold_slider.get(),
        )

        self.on_search(query)

    def get_max_results(self) -> int:
        """Get the max results value."""
        try:
            return int(self.max_results_entry.get())
        except ValueError:
            return 50

    def set_status(self, message: str, error: bool = False):
        """Update the status label."""
        color = COLORS['danger'] if error else COLORS['text_secondary']
        self.status_label.configure(text=message, text_color=color)

    def set_logged_in(self, logged_in: bool):
        """Update UI to reflect login state."""
        if logged_in:
            self.login_btn.configure(text="Logged In", state="disabled")
            self.set_status("Ready to search")
        else:
            self.login_btn.configure(text="Login to Facebook", state="normal")
            self.set_status("Not logged in")

    def set_searching(self, searching: bool):
        """Update UI during search."""
        if searching:
            self.search_btn.configure(text="Searching...", state="disabled")
        else:
            self.search_btn.configure(text="Search Marketplace", state="normal")
