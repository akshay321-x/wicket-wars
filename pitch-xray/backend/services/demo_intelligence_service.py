
import asyncio

from services.ai_service import AIService


class DemoIntelligenceService:

    def __init__(self):
        self.ai = None
        self.over_cache = {}
        self.clue_cache = {}
        self.lock = asyncio.Lock()

    def _get_ai(self):
        if self.ai is None:
            self.ai = AIService()
        return self.ai

    async def get_intelligence(self, context):
        fixture = context["fixture"]
        analytics = context["analytics"]
        over_context = context["over_context"]
        delivery_context = context["delivery_context"]

        fixture_id = fixture["id"]
        innings = delivery_context["innings"]
        over_number = delivery_context["over_number"]
        delivery_id = context["target_delivery_id"]

        previous_deliveries = analytics.get(
            "previous_deliveries", []
        )

        latest_delivery_id = (
            previous_deliveries[-1].get("id")
            if previous_deliveries
            else "innings_start"
        )

        # Refresh insight when the replay reaches a new delivery.
        over_key = (
            fixture_id,
            innings,
            over_number,
            latest_delivery_id,
        )

        # Share the same clue for the same delivery and context.
        clue_key = (
            fixture_id,
            innings,
            delivery_id,
            latest_delivery_id,
        )

        async with self.lock:
            ai = self._get_ai()

            if over_key not in self.over_cache:
                self.over_cache[over_key] = (
                    await ai.generate_over_insight(
                        fixture=fixture,
                        analytics=analytics,
                        over_context=over_context,
                    )
                )

            if clue_key not in self.clue_cache:
                self.clue_cache[clue_key] = (
                    await ai.generate_delivery_clue(
                        fixture=fixture,
                        analytics=analytics,
                        over_insight=self.over_cache[over_key],
                        delivery_context=delivery_context,
                    )
                )

            return {
                "success": True,
                "mode": "DEMO_REPLAY",
                "fixture_id": fixture_id,
                "target_delivery_id": delivery_id,
                "over_insight": self.over_cache[over_key],
                "delivery_clue": self.clue_cache[clue_key],
            }


demo_intelligence_service = DemoIntelligenceService()
