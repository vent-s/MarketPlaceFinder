"""SQLite database operations for persistent storage."""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from ..models.listing import Listing
from ..models.search import SearchQuery


class Database:
    """SQLite database for storing listings and searches."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or Path("data/marketplace.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_database(self):
        """Initialize database schema."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Listings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS listings (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                price REAL NOT NULL,
                currency TEXT DEFAULT 'USD',
                location TEXT,
                image_url TEXT,
                listing_url TEXT,
                seller_name TEXT,
                seller_id TEXT,
                description TEXT,
                condition TEXT,
                post_date TEXT,
                scraped_at TEXT NOT NULL,
                deal_score REAL DEFAULT 0,
                average_price REAL DEFAULT 0,
                discount_percent REAL DEFAULT 0,
                is_good_deal INTEGER DEFAULT 0,
                is_watched INTEGER DEFAULT 0,
                is_contacted INTEGER DEFAULT 0,
                is_purchased INTEGER DEFAULT 0,
                notes TEXT,
                search_id INTEGER,
                FOREIGN KEY (search_id) REFERENCES searches(id)
            )
        ''')

        # Searches table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS searches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                min_price REAL,
                max_price REAL,
                location TEXT,
                radius_miles INTEGER DEFAULT 40,
                sort_by TEXT DEFAULT 'best_match',
                condition TEXT,
                name TEXT,
                created_at TEXT NOT NULL,
                last_run TEXT,
                is_saved INTEGER DEFAULT 0,
                auto_refresh INTEGER DEFAULT 0,
                refresh_interval_minutes INTEGER DEFAULT 30,
                deal_threshold_percent REAL DEFAULT 20.0
            )
        ''')

        # Price history table for tracking prices over time
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id TEXT NOT NULL,
                price REAL NOT NULL,
                recorded_at TEXT NOT NULL,
                FOREIGN KEY (listing_id) REFERENCES listings(id)
            )
        ''')

        # Average prices by keyword for deal detection
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS keyword_averages (
                keyword TEXT PRIMARY KEY,
                average_price REAL NOT NULL,
                sample_count INTEGER NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')

        conn.commit()
        conn.close()

    # Listing operations
    def save_listing(self, listing: Listing, search_id: Optional[int] = None):
        """Save or update a listing."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO listings (
                id, title, price, currency, location, image_url, listing_url,
                seller_name, seller_id, description, condition, post_date,
                scraped_at, deal_score, average_price, discount_percent,
                is_good_deal, is_watched, is_contacted, is_purchased, notes, search_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            listing.id, listing.title, listing.price, listing.currency,
            listing.location, listing.image_url, listing.listing_url,
            listing.seller_name, listing.seller_id, listing.description,
            listing.condition,
            listing.post_date.isoformat() if listing.post_date else None,
            listing.scraped_at.isoformat(), listing.deal_score, listing.average_price,
            listing.discount_percent, int(listing.is_good_deal), int(listing.is_watched),
            int(listing.is_contacted), int(listing.is_purchased), listing.notes, search_id
        ))

        conn.commit()
        conn.close()

    def save_listings(self, listings: List[Listing], search_id: Optional[int] = None):
        """Save multiple listings."""
        for listing in listings:
            self.save_listing(listing, search_id)

    def get_listing(self, listing_id: str) -> Optional[Listing]:
        """Get a listing by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM listings WHERE id = ?', (listing_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return self._row_to_listing(row)
        return None

    def get_listings_by_search(self, search_id: int) -> List[Listing]:
        """Get all listings for a search."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            'SELECT * FROM listings WHERE search_id = ? ORDER BY scraped_at DESC',
            (search_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_listing(row) for row in rows]

    def get_watched_listings(self) -> List[Listing]:
        """Get all watched listings."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM listings WHERE is_watched = 1 ORDER BY scraped_at DESC')
        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_listing(row) for row in rows]

    def get_good_deals(self) -> List[Listing]:
        """Get all listings marked as good deals."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM listings WHERE is_good_deal = 1 ORDER BY discount_percent DESC')
        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_listing(row) for row in rows]

    def update_listing_status(self, listing_id: str, **kwargs):
        """Update listing status fields."""
        valid_fields = {'is_watched', 'is_contacted', 'is_purchased', 'notes'}
        updates = {k: v for k, v in kwargs.items() if k in valid_fields}

        if not updates:
            return

        conn = self._get_connection()
        cursor = conn.cursor()

        set_clause = ', '.join(f'{k} = ?' for k in updates.keys())
        values = list(updates.values()) + [listing_id]

        cursor.execute(f'UPDATE listings SET {set_clause} WHERE id = ?', values)
        conn.commit()
        conn.close()

    def _row_to_listing(self, row) -> Listing:
        """Convert a database row to a Listing object."""
        post_date = None
        if row['post_date']:
            try:
                post_date = datetime.fromisoformat(row['post_date'])
            except (ValueError, TypeError):
                pass

        scraped_at = datetime.now()
        if row['scraped_at']:
            try:
                scraped_at = datetime.fromisoformat(row['scraped_at'])
            except (ValueError, TypeError):
                pass

        return Listing(
            id=row['id'],
            title=row['title'],
            price=row['price'],
            currency=row['currency'] or 'USD',
            location=row['location'] or '',
            image_url=row['image_url'] or '',
            listing_url=row['listing_url'] or '',
            seller_name=row['seller_name'] or '',
            seller_id=row['seller_id'] or '',
            description=row['description'] or '',
            condition=row['condition'] or '',
            post_date=post_date,
            scraped_at=scraped_at,
            deal_score=row['deal_score'] or 0,
            average_price=row['average_price'] or 0,
            discount_percent=row['discount_percent'] or 0,
            is_good_deal=bool(row['is_good_deal']),
            is_watched=bool(row['is_watched']),
            is_contacted=bool(row['is_contacted']),
            is_purchased=bool(row['is_purchased']),
            notes=row['notes'] or '',
        )

    # Search operations
    def save_search(self, query: SearchQuery) -> int:
        """Save a search query and return its ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        if query.id:
            # Update existing
            cursor.execute('''
                UPDATE searches SET
                    keyword = ?, min_price = ?, max_price = ?, location = ?,
                    radius_miles = ?, sort_by = ?, condition = ?, name = ?,
                    last_run = ?, is_saved = ?, auto_refresh = ?,
                    refresh_interval_minutes = ?, deal_threshold_percent = ?
                WHERE id = ?
            ''', (
                query.keyword, query.min_price, query.max_price, query.location,
                query.radius_miles, query.sort_by, query.condition, query.name,
                query.last_run.isoformat() if query.last_run else None,
                int(query.is_saved), int(query.auto_refresh),
                query.refresh_interval_minutes, query.deal_threshold_percent,
                query.id
            ))
            search_id = query.id
        else:
            # Insert new
            cursor.execute('''
                INSERT INTO searches (
                    keyword, min_price, max_price, location, radius_miles,
                    sort_by, condition, name, created_at, last_run, is_saved,
                    auto_refresh, refresh_interval_minutes, deal_threshold_percent
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                query.keyword, query.min_price, query.max_price, query.location,
                query.radius_miles, query.sort_by, query.condition, query.name,
                query.created_at.isoformat(),
                query.last_run.isoformat() if query.last_run else None,
                int(query.is_saved), int(query.auto_refresh),
                query.refresh_interval_minutes, query.deal_threshold_percent
            ))
            search_id = cursor.lastrowid

        conn.commit()
        conn.close()

        return search_id

    def get_saved_searches(self) -> List[SearchQuery]:
        """Get all saved searches."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM searches WHERE is_saved = 1 ORDER BY created_at DESC')
        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_search(row) for row in rows]

    def delete_search(self, search_id: int):
        """Delete a search and its associated listings."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM listings WHERE search_id = ?', (search_id,))
        cursor.execute('DELETE FROM searches WHERE id = ?', (search_id,))

        conn.commit()
        conn.close()

    def _row_to_search(self, row) -> SearchQuery:
        """Convert a database row to a SearchQuery object."""
        created_at = datetime.now()
        if row['created_at']:
            try:
                created_at = datetime.fromisoformat(row['created_at'])
            except (ValueError, TypeError):
                pass

        last_run = None
        if row['last_run']:
            try:
                last_run = datetime.fromisoformat(row['last_run'])
            except (ValueError, TypeError):
                pass

        return SearchQuery(
            id=row['id'],
            keyword=row['keyword'],
            min_price=row['min_price'],
            max_price=row['max_price'],
            location=row['location'] or '',
            radius_miles=row['radius_miles'] or 40,
            sort_by=row['sort_by'] or 'best_match',
            condition=row['condition'] or '',
            name=row['name'] or '',
            created_at=created_at,
            last_run=last_run,
            is_saved=bool(row['is_saved']),
            auto_refresh=bool(row['auto_refresh']),
            refresh_interval_minutes=row['refresh_interval_minutes'] or 30,
            deal_threshold_percent=row['deal_threshold_percent'] or 20.0,
        )

    # Price tracking
    def record_price(self, listing_id: str, price: float):
        """Record a price observation for tracking."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO price_history (listing_id, price, recorded_at)
            VALUES (?, ?, ?)
        ''', (listing_id, price, datetime.now().isoformat()))

        conn.commit()
        conn.close()

    def get_price_history(self, listing_id: str) -> List[tuple]:
        """Get price history for a listing."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT price, recorded_at FROM price_history
            WHERE listing_id = ? ORDER BY recorded_at
        ''', (listing_id,))
        rows = cursor.fetchall()
        conn.close()

        return [(row['price'], row['recorded_at']) for row in rows]

    def update_keyword_average(self, keyword: str, average_price: float, sample_count: int):
        """Update the average price for a keyword."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO keyword_averages (keyword, average_price, sample_count, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (keyword.lower(), average_price, sample_count, datetime.now().isoformat()))

        conn.commit()
        conn.close()

    def get_keyword_average(self, keyword: str) -> Optional[tuple]:
        """Get the average price for a keyword."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            'SELECT average_price, sample_count FROM keyword_averages WHERE keyword = ?',
            (keyword.lower(),)
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            return (row['average_price'], row['sample_count'])
        return None
