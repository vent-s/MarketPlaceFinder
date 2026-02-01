"""Search query model for Facebook Marketplace searches."""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


@dataclass
class SearchQuery:
    """Represents a search query with filters."""

    keyword: str
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    location: str = ""
    radius_miles: int = 40
    sort_by: str = "best_match"  # best_match, price_low, price_high, date_new
    condition: str = ""  # new, used_like_new, used_good, used_fair

    # Metadata
    id: Optional[int] = None
    name: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    last_run: Optional[datetime] = None
    is_saved: bool = False
    auto_refresh: bool = False
    refresh_interval_minutes: int = 30

    # Deal detection settings
    deal_threshold_percent: float = 20.0  # Flag items X% below average

    def build_url(self, base_url: str = "https://www.facebook.com/marketplace") -> str:
        """Build the marketplace search URL with filters."""
        params = []

        # Add search query
        if self.keyword:
            params.append(f"query={self.keyword.replace(' ', '%20')}")

        # Add price filters
        if self.min_price is not None:
            params.append(f"minPrice={int(self.min_price)}")
        if self.max_price is not None:
            params.append(f"maxPrice={int(self.max_price)}")

        # Add sort
        sort_map = {
            'best_match': 'BEST_MATCH',
            'price_low': 'PRICE_ASCEND',
            'price_high': 'PRICE_DESCEND',
            'date_new': 'CREATION_TIME_DESCEND',
        }
        if self.sort_by in sort_map:
            params.append(f"sortBy={sort_map[self.sort_by]}")

        # Build URL
        url = f"{base_url}/search"
        if params:
            url += "?" + "&".join(params)

        return url

    @property
    def display_name(self) -> str:
        """Get display name for this search."""
        if self.name:
            return self.name
        parts = [self.keyword]
        if self.min_price is not None or self.max_price is not None:
            price_range = f"${self.min_price or 0}-${self.max_price or '∞'}"
            parts.append(price_range)
        if self.location:
            parts.append(self.location)
        return " | ".join(parts)

    @property
    def filters_summary(self) -> str:
        """Get a summary of active filters."""
        filters = []

        if self.min_price is not None:
            filters.append(f"Min: ${self.min_price}")
        if self.max_price is not None:
            filters.append(f"Max: ${self.max_price}")
        if self.location:
            filters.append(f"Near: {self.location}")
        if self.radius_miles != 40:
            filters.append(f"Radius: {self.radius_miles}mi")
        if self.condition:
            filters.append(f"Condition: {self.condition}")

        return ", ".join(filters) if filters else "No filters"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'keyword': self.keyword,
            'min_price': self.min_price,
            'max_price': self.max_price,
            'location': self.location,
            'radius_miles': self.radius_miles,
            'sort_by': self.sort_by,
            'condition': self.condition,
            'name': self.name,
            'created_at': self.created_at.isoformat(),
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'is_saved': self.is_saved,
            'auto_refresh': self.auto_refresh,
            'refresh_interval_minutes': self.refresh_interval_minutes,
            'deal_threshold_percent': self.deal_threshold_percent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'SearchQuery':
        """Create from dictionary."""
        created_at = datetime.now()
        if data.get('created_at'):
            try:
                created_at = datetime.fromisoformat(data['created_at'])
            except (ValueError, TypeError):
                pass

        last_run = None
        if data.get('last_run'):
            try:
                last_run = datetime.fromisoformat(data['last_run'])
            except (ValueError, TypeError):
                pass

        return cls(
            id=data.get('id'),
            keyword=data.get('keyword', ''),
            min_price=data.get('min_price'),
            max_price=data.get('max_price'),
            location=data.get('location', ''),
            radius_miles=data.get('radius_miles', 40),
            sort_by=data.get('sort_by', 'best_match'),
            condition=data.get('condition', ''),
            name=data.get('name', ''),
            created_at=created_at,
            last_run=last_run,
            is_saved=data.get('is_saved', False),
            auto_refresh=data.get('auto_refresh', False),
            refresh_interval_minutes=data.get('refresh_interval_minutes', 30),
            deal_threshold_percent=data.get('deal_threshold_percent', 20.0),
        )
