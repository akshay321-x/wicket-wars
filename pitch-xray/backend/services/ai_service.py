
import json
import logging
from typing import Any

from google import genai
from google.genai import types

from config import settings

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Raised when Gemini insight generation fails."""


class AIService:

    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise AIServiceError(
                "GEMINI_API_KEY is missing from the .env file."
            )

        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

        self.model = settings.GEMINI_MODEL

    # --------------------------------------------------
    # COMMON GEMINI JSON GENERATOR
    # --------------------------------------------------

    async def _generate_json(
        self,
        prompt: str,
    ) -> dict[str, Any]:

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )

            if not response.text:
                raise AIServiceError(
                    "Gemini returned an empty response."
                )

            result = json.loads(response.text)

            if not isinstance(result, dict):
                raise AIServiceError(
                    "Gemini returned an unexpected JSON structure."
                )

            return result

        except AIServiceError:
            raise

        except json.JSONDecodeError as error:
            logger.exception("Gemini returned invalid JSON.")
            raise AIServiceError(
                "Gemini returned invalid JSON."
            ) from error

        except Exception as error:
            logger.exception("Gemini generation failed.")
            raise AIServiceError(
                "Unable to generate AI insights."
            ) from error

    # --------------------------------------------------
    # LEVEL 1: OVER-LEVEL STRATEGIC INTELLIGENCE
    # --------------------------------------------------

    async def generate_over_insight(
        self,
        fixture: dict[str, Any],
        analytics: dict[str, Any],
        over_context: dict[str, Any],
    ) -> dict[str, Any]:

        if not fixture or not analytics or not over_context:
            raise AIServiceError(
                "Fixture, analytics and over context are required."
            )

        evidence = {
            "fixture": fixture,
            "analytics": analytics,
            "over_context": over_context,
        }

        prompt = f"""
You are WICKET WARS, an expert cricket match intelligence system.

Generate a strategic analysis for the current over.

Use ONLY the supplied match data.

OBJECTIVES:
1. Identify important batting and bowling patterns.
2. Explain the current match situation.
3. Identify tactical strengths and weaknesses supported by data.
4. Highlight important trends from previous overs.
5. Explain what fans should watch during this over.

STRICT RULES:
- Never invent statistics or match events.
- Never invent field positions or bowling speeds.
- Never assume a batter's balls faced if not supplied.
- Never assume every wicket is credited to the bowler.
- Clearly distinguish observed facts from interpretation.
- Do not guarantee future outcomes.
- Mention data limitations where necessary.
- If evidence is insufficient, say so.

Return ONLY valid JSON in this structure:

{{
    "title": "Strategic headline for this over",
    "innings": 1,
    "over_number": 19,
    "summary": "Short strategic analysis.",
    "key_observations": [
        {{
            "observation": "Observed statistical fact",
            "evidence": "Supporting supplied statistic"
        }}
    ],
    "batting_analysis": "Analysis supported by supplied data.",
    "bowling_analysis": "Analysis supported by supplied data.",
    "what_to_watch": [
        "A pattern or tactical possibility fans should watch"
    ],
    "data_limitations": [],
    "confidence": "medium"
}}

Confidence must be high, medium or low.

MATCH CONTEXT:
{json.dumps(evidence, ensure_ascii=False, default=str)}
"""

        result = await self._generate_json(prompt)

        required_fields = [
            "title",
            "summary",
            "key_observations",
            "what_to_watch",
        ]

        for field in required_fields:
            if field not in result:
                raise AIServiceError(
                    f"Over insight missing field: {field}"
                )

        if not isinstance(result["key_observations"], list):
            raise AIServiceError(
                "Invalid key_observations format."
            )

        if not isinstance(result["what_to_watch"], list):
            raise AIServiceError(
                "Invalid what_to_watch format."
            )

        return {
            "fixture_id": fixture.get("id"),
            "innings": over_context.get("innings"),
            "over_number": over_context.get("over_number"),
            "model": self.model,
            "insight_type": "over_strategy",
            "title": result.get("title", ""),
            "summary": result.get("summary", ""),
            "key_observations": result.get(
                "key_observations", []
            ),
            "batting_analysis": result.get(
                "batting_analysis", ""
            ),
            "bowling_analysis": result.get(
                "bowling_analysis", ""
            ),
            "what_to_watch": result.get(
                "what_to_watch", []
            ),
            "data_limitations": result.get(
                "data_limitations", []
            ),
            "confidence": result.get("confidence", "low"),
        }

    # --------------------------------------------------
    # LEVEL 2: DELIVERY-LEVEL AI CLUE
    # --------------------------------------------------

    async def generate_delivery_clue(
        self,
        fixture: dict[str, Any],
        analytics: dict[str, Any],
        over_insight: dict[str, Any],
        delivery_context: dict[str, Any],
    ) -> dict[str, Any]:

        if not all([
            fixture,
            analytics,
            over_insight,
            delivery_context,
        ]):
            raise AIServiceError(
                "Fixture, analytics, over insight and "
                "delivery context are required."
            )

        evidence = {
            "fixture": fixture,
            "analytics": analytics,
            "over_strategy": over_insight,
            "delivery_context": delivery_context,
        }

        prompt = f"""
You are WICKET WARS, a cricket prediction intelligence assistant.

Generate ONE concise clue for the NEXT upcoming delivery.

The user will use this clue to make a cricket prediction.

Use the over-level strategic analysis together with the
latest delivery and match context.

OBJECTIVES:
1. Identify the most relevant pattern for the next delivery.
2. Consider the batter, bowler and recent deliveries.
3. Use the over-level strategy as supporting context.
4. Provide a useful clue without revealing an unsupported certainty.
5. Make the clue understandable to ordinary cricket fans.

STRICT RULES:
- Do not invent player statistics or match events.
- Do not claim to know the bowler's intended delivery.
- Do not invent field placements or bowling speeds.
- Do not guarantee the next delivery's outcome.
- Clearly distinguish evidence from tactical interpretation.
- Do not simply repeat the over-level insight.
- If evidence is insufficient, explicitly communicate uncertainty.
- Do not reveal a guaranteed prediction or winning answer.

Return ONLY valid JSON in this exact structure:

{{
    "innings": 1,
    "over_number": 19,
    "delivery_number": 1,
    "headline": "Short clue headline",
    "clue": "One or two concise sentences for the user.",
    "supporting_evidence": [
        "Specific statistic or observed pattern"
    ],
    "watch_for": [
        "A possible tactical pattern"
    ],
    "confidence": "medium",
    "data_limitations": []
}}

Confidence must be high, medium or low.

MATCH AND DELIVERY CONTEXT:
{json.dumps(evidence, ensure_ascii=False, default=str)}
"""

        result = await self._generate_json(prompt)

        required_fields = [
            "headline",
            "clue",
            "supporting_evidence",
            "watch_for",
        ]

        for field in required_fields:
            if field not in result:
                raise AIServiceError(
                    f"Delivery clue missing field: {field}"
                )

        if not isinstance(result["supporting_evidence"], list):
            raise AIServiceError(
                "Invalid supporting_evidence format."
            )

        if not isinstance(result["watch_for"], list):
            raise AIServiceError(
                "Invalid watch_for format."
            )

        return {
            "fixture_id": fixture.get("id"),
            "innings": delivery_context.get("innings"),
            "over_number": delivery_context.get("over_number"),
            "delivery_number": delivery_context.get("delivery_number"),
            "model": self.model,
            "insight_type": "delivery_clue",
            "headline": result.get("headline", ""),
            "clue": result.get("clue", ""),
            "supporting_evidence": result.get(
                "supporting_evidence", []
            ),
            "watch_for": result.get("watch_for", []),
            "confidence": result.get("confidence", "low"),
            "data_limitations": result.get(
                "data_limitations", []
            ),
        }

    # --------------------------------------------------
    # LEGACY: GENERAL MATCH INSIGHTS
    # --------------------------------------------------

    @staticmethod
    def _build_prompt(
        fixture: dict[str, Any],
        analytics: dict[str, Any],
    ) -> str:

        evidence = {
            "fixture": fixture,
            "analytics": analytics,
        }

        return f"""
You are WICKET WARS, an analytical cricket companion.

Explain match developments using ONLY supplied match data.

STRICT RULES:
1. Do not invent statistics or events.
2. Every analytical claim must be supported by evidence.
3. Clearly distinguish facts from interpretations.
4. Do not describe a completed match as live.
5. Do not guarantee future outcomes.
6. If data is insufficient, say so.
7. Keep explanations concise and useful.

Return ONLY valid JSON:

{{
  "headline": "Short match headline",
  "summary": "Two or three sentences explaining the match.",
  "insights": [
    {{
      "title": "Short insight title",
      "observation": "What the statistics show.",
      "interpretation": "Why this matters tactically.",
      "evidence": ["Specific supplied statistic"],
      "confidence": "high"
    }}
  ],
  "data_limitations": []
}}

Generate up to five useful insights when supported by evidence.

Confidence must be high, medium or low.

MATCH DATA:
{json.dumps(evidence, ensure_ascii=False, default=str)}
"""

    async def generate_insights(
        self,
        fixture: dict[str, Any],
        analytics: dict[str, Any],
    ) -> dict[str, Any]:

        if not fixture or not analytics:
            raise AIServiceError(
                "Fixture and analytics data are required."
            )

        result = await self._generate_json(
            self._build_prompt(fixture, analytics)
        )

        if not isinstance(result.get("insights"), list):
            raise AIServiceError(
                "Gemini response is missing its insights list."
            )

        return {
            "fixture_id": fixture.get("id"),
            "data_mode": fixture.get("data_mode"),
            "model": self.model,
            "headline": result.get("headline", ""),
            "summary": result.get("summary", ""),
            "insights": result["insights"],
            "data_limitations": result.get(
                "data_limitations", []
            ),
        }
