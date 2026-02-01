"""Listing data model for Facebook Marketplace items."""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Listing:
    """Represents a Facebook Marketplace listing."""

    id: str
    title: str
    price: float
    currency: str = "USD"
    location: str = ""
    image_url: str = ""
    listing_url: str = ""
    seller_name: str = ""
    seller_id: str = ""
    description: str = ""
    condition: str = ""
    post_date: Optional[datetime] = None
    scraped_at: datetime = field(default_factory=datetime.now)

    # Deal analysis fields
    deal_score: float = 0.0
    average_price: float = 0.0
    discount_percent: float = 0.0
    is_good_deal: bool = False

    # Tracking fields
    is_watched: bool = False
    is_contacted: bool = False
    is_purchased: bool = False
    notes: str = ""

    @property
    def price_display(self) -> str:
        """Format price for display."""
        if self.price == 0:
            return "Free"
        return f"${self.price:,.2f}"

    @property
    def discount_display(self) -> str:
        """Format discount percentage for display."""
        if self.discount_percent > 0:
            return f"-{self.discount_percent:.0f}%"
        return ""

    @property
    def short_title(self) -> str:
        """Get a truncated title for display."""
        max_len = 50
        if len(self.title) <= max_len:
            return self.title
        return self.title[:max_len-3] + "..."

    def to_dict(self) -> dict:
        """Convert listing to dictionary."""
        return {
            'id': self.id,
            'title': self.title,
            'price': self.price,
            'currency': self.currency,
            'location': self.location,
            'image_url': self.image_url,
            'listing_url': self.listing_url,
            'seller_name': self.seller_name,
            'seller_id': self.seller_id,
            'description': self.description,
            'condition': self.condition,
            'post_date': self.post_date.isoformat() if self.post_date else None,
            'scraped_at': self.scraped_at.isoformat(),
            'deal_score': self.deal_score,
            'average_price': self.average_price,
            'discount_percent': self.discount_percent,
            'is_good_deal': self.is_good_deal,
            'is_watched': self.is_watched,
            'is_contacted': self.is_contacted,
            'is_purchased': self.is_purchased,
            'notes': self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Listing':
        """Create listing from dictionary."""
        post_date = None
        if data.get('post_date'):
            try:
                post_date = datetime.fromisoformat(data['post_date'])
            except (ValueError, TypeError):
                pass

        scraped_at = datetime.now()
        if data.get('scraped_at'):
            try:
                scraped_at = datetime.fromisoformat(data['scraped_at'])
            except (ValueError, TypeError):
                pass

        return cls(
            id=data.get('id', ''),
            title=data.get('title', ''),
            price=float(data.get('price', 0)),
            currency=data.get('currency', 'USD'),
            location=data.get('location', ''),
            image_url=data.get('image_url', ''),
            listing_url=data.get('listing_url', ''),
            seller_name=data.get('seller_name', ''),
            seller_id=data.get('seller_id', ''),
            description=data.get('description', ''),
            condition=data.get('condition', ''),
            post_date=post_date,
            scraped_at=scraped_at,
            deal_score=float(data.get('deal_score', 0)),
            average_price=float(data.get('average_price', 0)),
            discount_percent=float(data.get('discount_percent', 0)),
            is_good_deal=bool(data.get('is_good_deal', False)),
            is_watched=bool(data.get('is_watched', False)),
            is_contacted=bool(data.get('is_contacted', False)),
            is_purchased=bool(data.get('is_purchased', False)),
            notes=data.get('notes', ''),
        )

    def __str__(self) -> str:
        deal_indicator = " [DEAL!]" if self.is_good_deal else ""
        return f"{self.title} - {self.price_display}{deal_indicator}"
