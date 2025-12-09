"""Structured output models for sales agents using Pydantic."""

from pydantic import BaseModel, Field
from typing import Literal, Optional
from enum import Enum


class EmailTone(str, Enum):
    """Email tone options."""
    PROFESSIONAL = "professional"
    ENGAGING = "engaging"  
    CASUAL = "casual"
    URGENT = "urgent"
    FRIENDLY = "friendly"

class SalesEmail(BaseModel):
    """Structured output for sales email generation."""
    subject: str = Field(description="Compelling email subject line")
    body: str = Field(description="Email body content")
    tone: EmailTone = Field(description="Tone of the email")
    call_to_action: str = Field(description="Clear call-to-action for the recipient")
    personalization_notes: str = Field(description="Notes on how this email could be personalized")
    expected_response_rate: int = Field(ge=1, le=100, description="Expected response rate percentage")
    
    @classmethod
    def fallback(cls, raw_output: Any) -> "SalesEmail":
        """Create a fallback SalesEmail from raw output."""
        return cls(
            subject="Generated Email",
            body=str(raw_output),
            tone=EmailTone.PROFESSIONAL,
            call_to_action="Please reply if interested",
            personalization_notes="Generic email",
            expected_response_rate=10
        )


class EmailAnalysis(BaseModel):
    """Structured output for email analysis and evaluation."""
    effectiveness_score: int = Field(ge=1, le=10, description="Overall effectiveness score (1-10)")
    tone: EmailTone = Field(description="Detected tone of the email")
    word_count: int = Field(ge=0, description="Number of words in the email")
    has_call_to_action: bool = Field(description="Whether email contains a clear CTA")
    personalization_level: Literal["low", "medium", "high"] = Field(description="Level of personalization")
    improvement_suggestions: str = Field(description="Specific suggestions for improvement")
    strengths: str = Field(description="Key strengths of the email")
    weaknesses: str = Field(description="Areas that need improvement")
    
    @classmethod
    def fallback(cls, raw_output: Any) -> "EmailAnalysis":
        """Create a fallback EmailAnalysis from raw output."""
        word_count = len(str(raw_output).split()) if raw_output else 0
        return cls(
            effectiveness_score=5,
            tone=EmailTone.PROFESSIONAL,
            word_count=word_count,
            has_call_to_action=True,
            personalization_level="medium",
            improvement_suggestions="Consider more specific value propositions",
            strengths="Clear and professional",
            weaknesses="Could be more personalized"
        )


class EmailSubject(BaseModel):
    """Structured output for email subject generation."""
    primary_subject: str = Field(description="Main subject line recommendation")
    alternative_subjects: list[str] = Field(description="3 alternative subject lines", min_items=3, max_items=3)
    subject_type: Literal["question", "benefit", "urgency", "curiosity", "personal"] = Field(description="Type of subject line strategy")
    predicted_open_rate: int = Field(ge=1, le=100, description="Predicted open rate percentage")


class HTMLEmail(BaseModel):
    """Structured output for HTML email formatting."""
    html_content: str = Field(description="Complete HTML email content")
    css_classes_used: list[str] = Field(description="CSS classes applied")
    responsive_design: bool = Field(description="Whether email is mobile-responsive")
    estimated_render_time: str = Field(description="Estimated rendering time in email clients")
    compatibility_notes: str = Field(description="Notes on email client compatibility")


class GuardrailCheckOutput(BaseModel):
    """Base model for guardrail checks."""
    is_safe: bool = Field(description="Whether the input passes the safety check")
    reason: str = Field(description="Explanation of the decision")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in the decision (0.0-1.0)")


class ContentSafetyCheck(GuardrailCheckOutput):
    """Content safety guardrail output."""
    contains_spam_indicators: bool = Field(description="Whether content contains spam indicators")
    inappropriate_content: bool = Field(description="Whether content is inappropriate")
    policy_violations: list[str] = Field(description="List of any policy violations detected")


class BusinessContextCheck(GuardrailCheckOutput):
    """Business context guardrail output."""
    mentions_competitors: bool = Field(description="Whether content mentions competitors")
    off_brand_messaging: bool = Field(description="Whether messaging is off-brand")
    compliance_issues: list[str] = Field(description="List of compliance issues detected")


class PersonalDataCheck(GuardrailCheckOutput):
    """Personal data guardrail output."""
    contains_personal_names: bool = Field(description="Whether content contains personal names")
    contains_sensitive_data: bool = Field(description="Whether content contains sensitive data")
    data_types_found: list[str] = Field(description="Types of sensitive data found")


class ProspectResearch(BaseModel):
    """Structured output for prospect research (agent-of-agents pattern)."""
    company_overview: str = Field(description="2-3 sentence company overview")
    company_size: str = Field(description="Company size estimate (e.g., '200-500 employees', 'Series B startup')")
    industry: str = Field(description="Primary industry or sector")
    key_pain_points: list[str] = Field(description="Specific pain points related to SOC2/compliance/security", min_items=1, max_items=5)
    personalization_opportunities: list[str] = Field(description="Specific things to mention in outreach for personalization", min_items=1, max_items=5)
    recommended_approach: str = Field(description="How to angle the sales outreach (1-2 sentences)")
    recent_hooks: list[str] = Field(description="Recent news/events that create outreach opportunities (empty list if none)", max_items=3)
    confidence_level: Literal["high", "medium", "low"] = Field(description="Confidence in research findings based on available data")
