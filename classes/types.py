from enum import Enum

class SubscriptionType(Enum):
    """User subscription tiers for access control and feature availability."""
    FREE = "free"
    PRO = "pro"
    STUDENT = "student"
    ADMIN = "admin"
    BETA = "beta"
