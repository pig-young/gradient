from typing import List
from pydantic import Field
from .base import BaseSchema

class FlashCard(BaseSchema):
    front: str = Field(description="The question or term on the front of the card")
    back: str = Field(description="The answer or definition on the back of the card")
    tags: List[str] = Field(default_factory=list, description="Optional tags to categorize the card")

class FlashCardSet(BaseSchema):
    title: str = Field(description="Title of the flash card set")
    description: str = Field(description="Brief description of what the flash cards cover")
    cards: List[FlashCard] = Field(description="List of flash cards in the set")
    tags: List[str] = Field(default_factory=list, description="Optional tags for the entire set")
    
    def add_card(self, front: str, back: str, tags: List[str] = None) -> None:
        """Add a new flash card to the set."""
        self.cards.append(FlashCard(
            front=front,
            back=back,
            tags=tags or []
        ))
    
    def get_cards_by_tag(self, tag: str) -> List[FlashCard]:
        """Get all cards that have the specified tag."""
        return [card for card in self.cards if tag in card.tags]
    
    def shuffle_cards(self) -> None:
        """Randomly shuffle the order of cards in the set."""
        import random
        random.shuffle(self.cards)
