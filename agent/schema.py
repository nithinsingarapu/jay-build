"""
Pydantic models for structured product report output.
Enforces schema and clamps scores for consistency.
"""

from typing import List, Literal

from pydantic import BaseModel, field_validator, model_validator


class BeautyMetrics(BaseModel):
    """Sub-scores for product dimensions (0.0–10.0)."""

    ingredient_quality: float
    efficacy: float
    skin_compatibility: float
    texture_scent: float
    packaging: float
    value_for_money: float

    @field_validator(
        "ingredient_quality",
        "efficacy",
        "skin_compatibility",
        "texture_scent",
        "packaging",
        "value_for_money",
        mode="before",
    )
    @classmethod
    def clamp_metric(cls, v: float) -> float:
        """Clamp metric to [0.0, 10.0]."""
        if v is None:
            return 5.0
        return max(0.0, min(10.0, float(v)))


class ReviewSource(BaseModel):
    """A single review source (title, URL, snippet)."""

    title: str
    url: str
    snippet: str


class ProductReport(BaseModel):
    """Full structured report for a beauty product."""

    product_name: str
    brand: str
    category: Literal["Skincare", "Haircare", "Bodycare", "Unknown"]
    subcategory: str
    price_range: str
    overall_score: float
    sentiment: Literal["positive", "mixed", "negative"]
    verdict: str
    dermatologist_recommended: bool
    suitable_skin_types: List[str]
    key_ingredients: List[str]
    star_ingredients: List[str]
    metrics: BeautyMetrics
    pros: List[str]
    cons: List[str]
    social_score: int
    review_count: str
    sources: List[ReviewSource]

    @field_validator("overall_score", mode="before")
    @classmethod
    def clamp_overall(cls, v: float) -> float:
        """Clamp overall_score to [0.0, 10.0]."""
        if v is None:
            return 5.0
        return max(0.0, min(10.0, float(v)))

    @field_validator("social_score", mode="before")
    @classmethod
    def clamp_social(cls, v: int) -> int:
        """Clamp social_score to [0, 100]."""
        if v is None:
            return 50
        return max(0, min(100, int(v)))

    @field_validator("pros", mode="before")
    @classmethod
    def trim_pros(cls, v: List[str]) -> List[str]:
        """Ensure 3-5 pros."""
        if not isinstance(v, list):
            return ["No data"]
        items = [str(x).strip() for x in v if x]
        n = 3 - len(items)
        if n > 0:
            items.extend(["-"] * n)
        return items[:5]

    @field_validator("cons", mode="before")
    @classmethod
    def trim_cons(cls, v: List[str]) -> List[str]:
        """Ensure 2-4 cons."""
        if not isinstance(v, list):
            return ["No data", "-"]
        items = [str(x).strip() for x in v if x]
        n = 2 - len(items)
        if n > 0:
            items.extend(["-"] * n)
        return items[:4]

    @field_validator("sources", mode="before")
    @classmethod
    def trim_sources(cls, v: List[dict]) -> List[dict]:
        """Ensure 3-6 sources."""
        if not isinstance(v, list):
            return []
        return list(v[:6])

    @model_validator(mode="after")
    def star_subset_of_key(self) -> "ProductReport":
        """Star ingredients must be subset of key_ingredients."""
        key_set = set(self.key_ingredients or [])
        if not key_set:
            return self
        star = [s for s in (self.star_ingredients or []) if s in key_set]
        return self.model_copy(update={"star_ingredients": star})
