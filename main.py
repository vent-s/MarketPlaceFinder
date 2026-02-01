#!/usr/bin/env python3
"""
Facebook Marketplace Deal Finder

A desktop application for finding deals on Facebook Marketplace.
Features:
- Search marketplace by keyword with filters
- Automatic deal detection (items priced below average)
- Session persistence for easy re-login
- Export results to CSV

Usage:
    python main.py

Requirements:
    pip install -r requirements.txt
    playwright install chromium
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.gui.app import run_app


def main():
    """Main entry point."""
    print("=" * 60)
    print("Facebook Marketplace Deal Finder")
    print("=" * 60)
    print()
    print("Starting application...")
    print("- Click 'Login to Facebook' to authenticate")
    print("- Enter search terms and click 'Search Marketplace'")
    print("- Items priced below average will be highlighted as deals")
    print()
    print("Terminal will show search summaries and deal alerts.")
    print("=" * 60)
    print()

    try:
        run_app()
    except KeyboardInterrupt:
        print("\nApplication closed.")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
