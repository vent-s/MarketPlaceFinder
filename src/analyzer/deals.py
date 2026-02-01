"""Deal analysis and scoring for marketplace listings."""

from typing import List, Optional
from statistics import mean, median, stdev

from ..models.listing import Listing
from ..models.search import SearchQuery
from ..storage.database import Database


class DealAnalyzer:
    """Analyzes listings to identify good deals."""

    def __init__(self, database: Optional[Database] = None):
        self.db = database

    def analyze_listings(
        self,
        listings: List[Listing],
        query: SearchQuery,
        use_historical: bool = True
    ) -> List[Listing]:
        """
        Analyze a list of listings and score them for deals.

        Args:
            listings: List of listings to analyze
            query: The search query used
            use_historical: Whether to use historical average prices

        Returns:
            List of listings with deal scores populated
        """
        if not listings:
            return listings

        # Filter out free items and items without prices for average calculation
        priced_listings = [l for l in listings if l.price > 0]

        if not priced_listings:
            return listings

        # Calculate statistics from current results
        prices = [l.price for l in priced_listings]
        current_avg = mean(prices)
        current_median = median(prices)

        # Get historical average if available
        historical_avg = None
        historical_count = 0
        if use_historical and self.db:
            result = self.db.get_keyword_average(query.keyword)
            if result:
                historical_avg, historical_count = result

        # Use weighted average of historical and current if available
        if historical_avg and historical_count > 10:
            # Weight historical data more heavily if we have lots of samples
            weight = min(historical_count / 100, 0.7)  # Max 70% historical
            average_price = (historical_avg * weight) + (current_avg * (1 - weight))
        else:
            average_price = current_avg

        # Update historical average with new data
        if self.db:
            new_count = historical_count + len(priced_listings)
            if historical_avg:
                # Running average update
                new_avg = ((historical_avg * historical_count) + sum(prices)) / new_count
            else:
                new_avg = current_avg
            self.db.update_keyword_average(query.keyword, new_avg, new_count)

        # Score each listing
        threshold = query.deal_threshold_percent

        for listing in listings:
            listing.average_price = average_price

            if listing.price > 0:
                # Calculate discount percentage
                discount = ((average_price - listing.price) / average_price) * 100
                listing.discount_percent = max(0, discount)

                # Calculate deal score (0-100)
                # Higher score = better deal
                listing.deal_score = self._calculate_deal_score(
                    listing.price, average_price, current_median, prices
                )

                # Flag as good deal if above threshold
                listing.is_good_deal = listing.discount_percent >= threshold
            else:
                # Free items are always good deals
                listing.discount_percent = 100
                listing.deal_score = 100
                listing.is_good_deal = True

        return listings

    def _calculate_deal_score(
        self,
        price: float,
        average: float,
        median_price: float,
        all_prices: List[float]
    ) -> float:
        """
        Calculate a deal score from 0-100.

        Factors considered:
        - Distance from average (primary factor)
        - Distance from median
        - Position in price distribution
        """
        if price <= 0:
            return 100

        # Base score from average comparison
        discount_from_avg = (average - price) / average
        avg_score = 50 + (discount_from_avg * 100)  # 50 is neutral

        # Bonus/penalty from median comparison
        discount_from_median = (median_price - price) / median_price
        median_bonus = discount_from_median * 20

        # Position score - how many items are more expensive
        cheaper_count = sum(1 for p in all_prices if p > price)
        position_score = (cheaper_count / len(all_prices)) * 20

        # Combine scores
        total_score = avg_score + median_bonus + position_score

        # Clamp to 0-100
        return max(0, min(100, total_score))

    def get_deal_summary(self, listings: List[Listing]) -> dict:
        """
        Generate a summary of deals found.

        Returns:
            Dictionary with deal statistics
        """
        if not listings:
            return {
                'total': 0,
                'deals': 0,
                'avg_price': 0,
                'min_price': 0,
                'max_price': 0,
                'best_deal': None,
            }

        priced = [l for l in listings if l.price > 0]
        deals = [l for l in listings if l.is_good_deal]

        prices = [l.price for l in priced] if priced else [0]

        best_deal = None
        if deals:
            best_deal = max(deals, key=lambda l: l.discount_percent)

        return {
            'total': len(listings),
            'deals': len(deals),
            'deal_percent': (len(deals) / len(listings) * 100) if listings else 0,
            'avg_price': mean(prices) if prices else 0,
            'min_price': min(prices) if prices else 0,
            'max_price': max(prices) if prices else 0,
            'median_price': median(prices) if prices else 0,
            'best_deal': best_deal,
        }

    def print_summary(self, listings: List[Listing], query: SearchQuery):
        """Print a formatted summary to terminal."""
        summary = self.get_deal_summary(listings)

        print("\n" + "=" * 60)
        print(f"SEARCH RESULTS: {query.keyword}")
        print("=" * 60)
        print(f"Total Listings: {summary['total']}")
        print(f"Good Deals Found: {summary['deals']} ({summary['deal_percent']:.1f}%)")
        print(f"Price Range: ${summary['min_price']:.2f} - ${summary['max_price']:.2f}")
        print(f"Average Price: ${summary['avg_price']:.2f}")
        print(f"Median Price: ${summary['median_price']:.2f}")

        if summary['best_deal']:
            deal = summary['best_deal']
            print(f"\nBEST DEAL: {deal.title}")
            print(f"  Price: {deal.price_display} ({deal.discount_display} below average)")

        # List all good deals
        deals = [l for l in listings if l.is_good_deal]
        if deals:
            print(f"\n--- TOP DEALS ---")
            for i, deal in enumerate(sorted(deals, key=lambda l: l.discount_percent, reverse=True)[:10], 1):
                print(f"{i}. {deal.short_title}")
                print(f"   {deal.price_display} | {deal.discount_display} off | Score: {deal.deal_score:.0f}")
                print(f"   {deal.listing_url}")

        print("=" * 60 + "\n")

    def sort_by_deal_score(self, listings: List[Listing], descending: bool = True) -> List[Listing]:
        """Sort listings by deal score."""
        return sorted(listings, key=lambda l: l.deal_score, reverse=descending)

    def filter_good_deals(self, listings: List[Listing]) -> List[Listing]:
        """Return only listings flagged as good deals."""
        return [l for l in listings if l.is_good_deal]
