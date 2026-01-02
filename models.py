
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Text, DateTime, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Paste(Base):
    """
    Paste model representing a text paste with optional expiry and view limits.
    """
    __tablename__ = 'pastes'

    id = Column(String, primary_key=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    max_views = Column(Integer, nullable=True)
    view_count = Column(Integer, nullable=False, default=0)

    def is_available(self, current_time: datetime) -> bool:
        """
        Check if paste is available based on expiry and view count.
        
        Args:
            current_time: Current datetime to check against
            
        Returns:
            True if paste is available, False otherwise
        """
        # Check expiry
        if self.expires_at and current_time >= self.expires_at:
            return False
        
        # Check view limit
        if self.max_views is not None and self.view_count >= self.max_views:
            return False
        
        return True

    def get_remaining_views(self) -> Optional[int]:
        """
        Get remaining views for the paste.
        
        Returns:
            Remaining views as integer, or None if unlimited
        """
        if self.max_views is None:
            return None
        remaining = self.max_views - self.view_count
        return max(0, remaining)  # Never return negative

    def to_dict(self, current_time: datetime) -> dict:
        """
        Convert paste to dictionary for API response.
        
        Args:
            current_time: Current datetime for availability check
            
        Returns:
            Dictionary with paste data
        """
        return {
            "content": self.content,
            "remaining_views": self.get_remaining_views(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None
        }

