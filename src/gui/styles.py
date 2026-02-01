"""Theme and style configuration for the GUI."""

import customtkinter as ctk


# Color scheme
COLORS = {
    'primary': '#1877F2',       # Facebook blue
    'primary_hover': '#166FE5',
    'success': '#42B72A',       # Green for deals
    'success_hover': '#36A420',
    'warning': '#F7B928',       # Yellow for alerts
    'danger': '#FA383E',        # Red
    'bg_dark': '#18191A',       # Dark background
    'bg_medium': '#242526',     # Medium background
    'bg_light': '#3A3B3C',      # Light background
    'text_primary': '#E4E6EB',  # Primary text
    'text_secondary': '#B0B3B8', # Secondary text
    'border': '#3E4042',        # Border color
}

# Font settings
FONTS = {
    'title': ('Segoe UI', 20, 'bold'),
    'heading': ('Segoe UI', 16, 'bold'),
    'body': ('Segoe UI', 13),
    'body_bold': ('Segoe UI', 13, 'bold'),
    'small': ('Segoe UI', 11),
    'price': ('Segoe UI', 16, 'bold'),
    'deal': ('Segoe UI', 12, 'bold'),
}

# Spacing
PADDING = {
    'small': 5,
    'medium': 10,
    'large': 20,
}


def configure_theme():
    """Configure CustomTkinter theme settings."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")


def create_button_style(style: str = 'primary') -> dict:
    """Get button style configuration."""
    styles = {
        'primary': {
            'fg_color': COLORS['primary'],
            'hover_color': COLORS['primary_hover'],
            'text_color': 'white',
        },
        'success': {
            'fg_color': COLORS['success'],
            'hover_color': COLORS['success_hover'],
            'text_color': 'white',
        },
        'secondary': {
            'fg_color': COLORS['bg_light'],
            'hover_color': COLORS['border'],
            'text_color': COLORS['text_primary'],
        },
        'danger': {
            'fg_color': COLORS['danger'],
            'hover_color': '#E5343A',
            'text_color': 'white',
        },
    }
    return styles.get(style, styles['primary'])


def create_entry_style() -> dict:
    """Get entry/input style configuration."""
    return {
        'fg_color': COLORS['bg_light'],
        'border_color': COLORS['border'],
        'text_color': COLORS['text_primary'],
        'placeholder_text_color': COLORS['text_secondary'],
    }


def create_label_style(style: str = 'body') -> dict:
    """Get label style configuration."""
    return {
        'text_color': COLORS['text_primary'],
        'font': FONTS.get(style, FONTS['body']),
    }


def create_frame_style() -> dict:
    """Get frame style configuration."""
    return {
        'fg_color': COLORS['bg_medium'],
        'corner_radius': 8,
    }
