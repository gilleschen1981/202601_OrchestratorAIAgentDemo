"""Intent definition and recognition models."""

from typing import Any

from pydantic import BaseModel, Field


class IntentCategory(BaseModel):
    """Intent category for LLM filtering."""

    name: str = Field(..., description="Category identifier, e.g., 'order', 'patient'")
    description: str = Field(..., description="Category description for LLM context")


class IntentDefinition(BaseModel):
    """Intent definition model - represents a single intent configuration."""

    id: str = Field(..., description="Unique identifier, e.g., 'create_order'")
    name: str = Field(..., description="Intent name in verb_noun format")
    category: str = Field(..., description="Category tag for LLM filtering")
    description: str = Field(..., description="Detailed description for LLM inference")
    prerequisite: str | None = Field(
        default=None, description="Prerequisite condition, e.g., 'requires patient_id'"
    )
    agent_id: str = Field(..., description="Corresponding Agent ID")
    capabilities: list[str] = Field(
        default_factory=list, description="Required capabilities, maps to Agent Card"
    )
    input_template: dict[str, Any] = Field(
        default_factory=dict, description="Input parameter template"
    )
    output_template: dict[str, Any] = Field(
        default_factory=dict, description="Output format template"
    )
    examples: list[str] = Field(
        default_factory=list, description="Example user inputs for few-shot learning"
    )
    negative_examples: list[str] = Field(
        default_factory=list, description="Negative examples to distinguish similar intents"
    )


class AlternativeIntent(BaseModel):
    """Alternative intent suggestion with confidence score."""

    intent_id: str = Field(..., description="Intent identifier")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")


class RecognizedIntent(BaseModel):
    """Result of intent recognition by LLM."""

    intent_id: str = Field(..., description="Recognized intent identifier")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0.0-1.0)")
    reasoning: str = Field(..., description="LLM reasoning for the decision")
    extracted_parameters: dict[str, Any] = Field(
        default_factory=dict, description="Parameters extracted from user input"
    )
    alternative_intents: list[AlternativeIntent] = Field(
        default_factory=list, description="Alternative intent suggestions"
    )
    agent_id: str | None = Field(
        default=None, description="Resolved Agent ID from intent definition"
    )
