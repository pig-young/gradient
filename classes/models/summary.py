from typing import List, Optional
from pydantic import Field
from .base import BaseSchema

class KeyPoint(BaseSchema):
    text: str = Field(description="The key point text")
    importance: int = Field(ge=1, le=5, description="Importance level from 1-5")
    related_topics: List[str] = Field(default_factory=list, description="Related topics or concepts")
    
    def add_related_topic(self, topic: str) -> None:
        """Add a related topic to the key point."""
        if topic not in self.related_topics:
            self.related_topics.append(topic)

class Section(BaseSchema):
    title: str = Field(description="Title of the section")
    content: str = Field(description="Content of the section")
    key_points: List[KeyPoint] = Field(description="Key points from this section")
    
    def add_key_point(self, text: str, importance: int, related_topics: List[str] = None) -> None:
        """Add a new key point to the section."""
        self.key_points.append(KeyPoint(
            text=text,
            importance=importance,
            related_topics=related_topics or []
        ))
    
    def get_key_points_by_importance(self, min_importance: int = 1) -> List[KeyPoint]:
        """Get all key points with importance greater than or equal to min_importance."""
        return [kp for kp in self.key_points if kp.importance >= min_importance]

class Summary(BaseSchema):
    title: str = Field(description="Title of the summary")
    overview: str = Field(description="Brief overview of the content")
    sections: List[Section] = Field(description="List of sections in the summary")
    main_takeaways: List[str] = Field(description="Main takeaways from the content")
    tags: List[str] = Field(default_factory=list, description="Optional tags to categorize the summary")
    reading_time_minutes: Optional[int] = Field(None, description="Estimated reading time in minutes")
    
    def add_section(self, title: str, content: str) -> Section:
        """Add a new section to the summary."""
        section = Section(title=title, content=content, key_points=[])
        self.sections.append(section)
        return section
    
    def add_takeaway(self, takeaway: str) -> None:
        """Add a new main takeaway."""
        if takeaway not in self.main_takeaways:
            self.main_takeaways.append(takeaway)
    
    def get_all_key_points(self) -> List[KeyPoint]:
        """Get all key points from all sections."""
        return [kp for section in self.sections for kp in section.key_points]
    
    def get_key_points_by_importance(self, min_importance: int = 1) -> List[KeyPoint]:
        """Get all key points with importance greater than or equal to min_importance."""
        return [kp for kp in self.get_all_key_points() if kp.importance >= min_importance]
    
    def estimate_reading_time(self, words_per_minute: int = 200) -> int:
        """Estimate reading time based on content length."""
        total_words = len(self.overview.split()) + sum(len(section.content.split()) for section in self.sections)
        return max(1, round(total_words / words_per_minute))
