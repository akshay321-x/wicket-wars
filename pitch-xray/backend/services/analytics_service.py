
from collections import defaultdict


class AnalyticsService:
    """
    Computes match and innings analytics from normalized Sportmonks data.

    Sportmonks uses zero-based over indexes:
        0.1 = first over, ball 1
        0.6 = first over, ball 6
        1.1 = second over, ball 1

    Illegal deliveries can share the same ball number as the
    following legal delivery.
    """

    # --------------------------------------------------
    # BASIC HELPERS
    # --------------------------------------------------

    @staticmethod
    def _safe_int(value, default=0):
        try:
            return int(value) if value is not None else default
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _over_index(over_ball):
        """Return the zero-based over index."""
        try:
            return int(str(over_ball).strip().split(".")[0])
        except (TypeError, ValueError, IndexError):
            return 0

    @staticmethod
    def _ball_number(over_ball):
        """Return the ball position within the over."""
        try:
            return int(str(over_ball).strip().split(".")[1])
        except (TypeError, ValueError, IndexError):
            return 0

    @staticmethod
    def _innings_number(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _runs(delivery):
        runs = delivery.get("runs") or {}
        return AnalyticsService._safe_int(
            runs.get("total", runs.get("raw", 0))
        )

    @staticmethod
    def _is_legal(delivery):
        return bool(delivery.get("is_legal", True))

    @staticmethod
    def _is_wicket(delivery):
        return bool(delivery.get("is_wicket", False))

    # --------------------------------------------------
    # DELIVERY ORDERING
    # --------------------------------------------------

    @staticmethod
    def _sort_deliveries(deliveries):
        """
        Sort deliveries chronologically.

        Stable sorting preserves the original order of illegal
        and legal deliveries sharing the same ball notation.
        """
        return sorted(
            deliveries,
            key=lambda delivery: (
                AnalyticsService._innings_number(
                    delivery.get("innings")
                ),
                AnalyticsService._over_index(
                    delivery.get("over_ball")
                ),
                AnalyticsService._ball_number(
                    delivery.get("over_ball")
                ),
            ),
        )

    @staticmethod
    def _group_deliveries_by_innings(normalized_fixture):
        grouped = defaultdict(list)

        for delivery in normalized_fixture.get("deliveries", []):
            inning = delivery.get("innings")

            if inning is not None:
                grouped[str(inning)].append(delivery)

        for inning in grouped:
            grouped[inning] = AnalyticsService._sort_deliveries(
                grouped[inning]
            )

        return grouped

    @staticmethod
    def _get_current_innings(normalized_fixture):
        """Select the latest innings containing deliveries."""
        grouped = AnalyticsService._group_deliveries_by_innings(
            normalized_fixture
        )

        if not grouped:
            return None

        return max(
            grouped.keys(),
            key=AnalyticsService._innings_number,
        )

    # --------------------------------------------------
    # OVER GROUPING
    # --------------------------------------------------

    @staticmethod
    def _group_by_over(deliveries):
        grouped = defaultdict(list)

        sorted_deliveries = AnalyticsService._sort_deliveries(
            deliveries
        )

        for delivery in sorted_deliveries:
            over_index = AnalyticsService._over_index(
                delivery.get("over_ball")
            )

            if over_index >= 0:
                grouped[over_index].append(delivery)

        return dict(sorted(grouped.items()))

    @staticmethod
    def _summarize_over(over_index, deliveries):
        runs = sum(
            AnalyticsService._runs(d)
            for d in deliveries
        )

        wickets = sum(
            1 for d in deliveries
            if AnalyticsService._is_wicket(d)
        )

        legal_balls = sum(
            1 for d in deliveries
            if AnalyticsService._is_legal(d)
        )

        boundaries = sum(
            1 for d in deliveries
            if AnalyticsService._safe_int(
                (d.get("runs") or {}).get("raw")
            ) == 4
        )

        sixes = sum(
            1 for d in deliveries
            if AnalyticsService._safe_int(
                (d.get("runs") or {}).get("raw")
            ) == 6
        )

        return {
            "over": over_index + 1,
            "runs": runs,
            "wickets": wickets,
            "legal_balls": legal_balls,
            "boundaries": boundaries,
            "sixes": sixes,
            "deliveries": len(deliveries),
        }

    # --------------------------------------------------
    # MATCH PHASE ANALYSIS
    # --------------------------------------------------

    @staticmethod
    def _calculate_phases(deliveries):
        phases = {
            "powerplay": {
                "runs": 0,
                "wickets": 0,
                "legal_balls": 0,
            },
            "middle": {
                "runs": 0,
                "wickets": 0,
                "legal_balls": 0,
            },
            "death": {
                "runs": 0,
                "wickets": 0,
                "legal_balls": 0,
            },
        }

        for delivery in deliveries:
            over_number = AnalyticsService._over_index(
                delivery.get("over_ball")
            )

            if 0 <= over_number < 6:
                phase = "powerplay"
            elif 6 <= over_number < 15:
                phase = "middle"
            else:
                phase = "death"

            phases[phase]["runs"] += AnalyticsService._runs(
                delivery
            )

            phases[phase]["wickets"] += int(
                AnalyticsService._is_wicket(delivery)
            )

            phases[phase]["legal_balls"] += int(
                AnalyticsService._is_legal(delivery)
            )

        for phase_data in phases.values():
            balls = phase_data["legal_balls"]

            phase_data["run_rate"] = (
                round(phase_data["runs"] / (balls / 6), 2)
                if balls else 0
            )

        return phases

    # --------------------------------------------------
    # PLAYER ANALYSIS
    # --------------------------------------------------

    @staticmethod
    def _player_involvement(deliveries):
        players = {}

        def get_player(player_id, player_name):
            key = str(player_id or player_name or "unknown")

            if key not in players:
                players[key] = {
                    "player_id": player_id,
                    "name": player_name or "Unknown",
                    "batting_runs": 0,
                    "batting_deliveries": 0,
                    "fours": 0,
                    "sixes": 0,
                    "dismissals": 0,
                    "bowling_deliveries": 0,
                    "bowling_legal_balls": 0,
                    "bowling_wickets": 0,
                    "runs_conceded": 0,
                }

            return players[key]

        for delivery in deliveries:
            batter_id = delivery.get("batter_id")
            bowler_id = delivery.get("bowler_id")

            batter_info = delivery.get("batter") or {}
            bowler_info = delivery.get("bowler") or {}

            batter_name = (
                batter_info.get("fullname")
                or batter_info.get("name")
                if isinstance(batter_info, dict)
                else str(batter_info)
            )

            bowler_name = (
                bowler_info.get("fullname")
                or bowler_info.get("name")
                if isinstance(bowler_info, dict)
                else str(bowler_info)
            )

            batter = get_player(batter_id, batter_name)
            bowler = get_player(bowler_id, bowler_name)

            runs = delivery.get("runs") or {}
            batter_runs = AnalyticsService._safe_int(
                runs.get("raw")
            )

            batter["batting_runs"] += batter_runs
            batter["batting_deliveries"] += 1

            if batter_runs == 4:
                batter["fours"] += 1
            elif batter_runs == 6:
                batter["sixes"] += 1

            bowler["bowling_deliveries"] += 1

            bowler["bowling_legal_balls"] += int(
                AnalyticsService._is_legal(delivery)
            )

            bowler["runs_conceded"] += AnalyticsService._runs(
                delivery
            )

            if AnalyticsService._is_wicket(delivery):
                dismissed_id = delivery.get(
                    "dismissed_batter_id"
                )

                if dismissed_id is not None:
                    dismissed = get_player(dismissed_id, None)
                    dismissed["dismissals"] += 1

                bowler["bowling_wickets"] += 1

        return list(players.values())

    # --------------------------------------------------
    # INNINGS ANALYTICS
    # --------------------------------------------------

    @staticmethod
    def analyze_innings(innings):
        deliveries = AnalyticsService._sort_deliveries(
            innings.get("deliveries", [])
        )

        total_runs = sum(
            AnalyticsService._runs(d)
            for d in deliveries
        )

        wickets = sum(
            1 for d in deliveries
            if AnalyticsService._is_wicket(d)
        )

        legal_balls = sum(
            1 for d in deliveries
            if AnalyticsService._is_legal(d)
        )

        grouped_overs = AnalyticsService._group_by_over(
            deliveries
        )

        over_summaries = [
            AnalyticsService._summarize_over(over, balls)
            for over, balls in grouped_overs.items()
        ]

        run_rate = (
            round(total_runs / (legal_balls / 6), 2)
            if legal_balls else 0
        )

        return {
            "inning": innings.get("inning"),
            "team_id": innings.get("team_id"),
            "runs": total_runs,
            "wickets": wickets,
            "legal_balls": legal_balls,
            "overs": f"{legal_balls // 6}.{legal_balls % 6}",
            "run_rate": run_rate,
            "official_runs": innings.get("official_runs"),
            "official_wickets": innings.get("official_wickets"),
            "fours": sum(
                1 for d in deliveries
                if AnalyticsService._safe_int(
                    (d.get("runs") or {}).get("raw")
                ) == 4
            ),
            "sixes": sum(
                1 for d in deliveries
                if AnalyticsService._safe_int(
                    (d.get("runs") or {}).get("raw")
                ) == 6
            ),
            "phases": AnalyticsService._calculate_phases(
                deliveries
            ),
            "recent_overs": over_summaries[-5:],
            "over_summaries": over_summaries,
            "players": AnalyticsService._player_involvement(
                deliveries
            ),
        }

    # --------------------------------------------------
    # FIXTURE ANALYTICS
    # --------------------------------------------------

    @staticmethod
    def analyze_fixture(normalized_fixture):
        innings_data = normalized_fixture.get("innings", [])

        deliveries_by_innings = (
            AnalyticsService._group_deliveries_by_innings(
                normalized_fixture
            )
        )

        analyzed_innings = []

        for inning in innings_data:
            inning_number = inning.get("inning")

            inning_deliveries = deliveries_by_innings.get(
                str(inning_number), []
            )

            inning_with_deliveries = {
                **inning,
                "deliveries": inning_deliveries,
            }

            analyzed_innings.append(
                AnalyticsService.analyze_innings(
                    inning_with_deliveries
                )
            )

        chase_target = None

        if len(innings_data) >= 2:
            first_innings_score = innings_data[0].get(
                "official_runs"
            )

            if first_innings_score is not None:
                chase_target = (
                    AnalyticsService._safe_int(
                        first_innings_score
                    ) + 1
                )

        return {
            "fixture_id": (
                normalized_fixture.get("fixture") or {}
            ).get("id"),
            "innings": analyzed_innings,
            "chase_target": chase_target,
            "data_mode": (
                normalized_fixture.get("fixture") or {}
            ).get("data_mode"),
        }

    # --------------------------------------------------
    # OVER-LEVEL AI CONTEXT
    # --------------------------------------------------

    @staticmethod
    def build_over_context(normalized_fixture, analytics):
        current_innings = (
            AnalyticsService._get_current_innings(
                normalized_fixture
            )
        )

        if current_innings is None:
            return {
                "current_innings": None,
                "current_over": None,
                "previous_over_summary": None,
                "recent_overs": [],
                "legal_balls_in_current_over": 0,
            }

        grouped_by_innings = (
            AnalyticsService._group_deliveries_by_innings(
                normalized_fixture
            )
        )

        inning_deliveries = grouped_by_innings.get(
            str(current_innings), []
        )

        grouped = AnalyticsService._group_by_over(
            inning_deliveries
        )

        if not grouped:
            return {
                "current_innings": current_innings,
                "current_over": 1,
                "previous_over_summary": None,
                "recent_overs": [],
                "legal_balls_in_current_over": 0,
            }

        latest_over = max(grouped)
        latest_deliveries = grouped[latest_over]

        legal_balls = sum(
            1 for d in latest_deliveries
            if AnalyticsService._is_legal(d)
        )

        completed = legal_balls >= 6

        # Convert zero-based provider index to human over number.
        current_over = (
            latest_over + 2 if completed
            else latest_over + 1
        )

        return {
            "current_innings": current_innings,
            "current_over": current_over,
            "previous_over_summary": (
                AnalyticsService._summarize_over(
                    latest_over,
                    latest_deliveries,
                )
                if completed else None
            ),
            "recent_overs": [
                AnalyticsService._summarize_over(over, balls)
                for over, balls in list(grouped.items())[-5:]
            ],
            "legal_balls_in_current_over": (
                0 if completed else legal_balls
            ),
        }

    # --------------------------------------------------
    # DELIVERY-LEVEL AI CONTEXT
    # --------------------------------------------------

    @staticmethod
    def build_delivery_context(normalized_fixture, analytics):
        current_innings = (
            AnalyticsService._get_current_innings(
                normalized_fixture
            )
        )

        if current_innings is None:
            return {
                "current_innings": None,
                "next_over": 1,
                "next_ball_number": 1,
                "legal_balls_in_innings": 0,
                "recent_deliveries": [],
            }

        grouped_by_innings = (
            AnalyticsService._group_deliveries_by_innings(
                normalized_fixture
            )
        )

        inning_deliveries = grouped_by_innings.get(
            str(current_innings), []
        )

        grouped = AnalyticsService._group_by_over(
            inning_deliveries
        )

        if not grouped:
            return {
                "current_innings": current_innings,
                "next_over": 1,
                "next_ball_number": 1,
                "legal_balls_in_innings": 0,
                "recent_deliveries": [],
            }

        latest_over = max(grouped)
        latest_deliveries = grouped[latest_over]

        legal_balls_in_over = sum(
            1 for d in latest_deliveries
            if AnalyticsService._is_legal(d)
        )

        legal_balls_in_innings = sum(
            1 for d in inning_deliveries
            if AnalyticsService._is_legal(d)
        )

        # Predict the next legal delivery.
        if legal_balls_in_over >= 6:
            next_over = latest_over + 2
            next_ball_number = 1
        else:
            next_over = latest_over + 1
            next_ball_number = legal_balls_in_over + 1

        return {
            "current_innings": current_innings,
            "next_over": next_over,
            "next_ball_number": next_ball_number,
            "legal_balls_in_innings": legal_balls_in_innings,
            "recent_deliveries": inning_deliveries[-12:],
        }

    # --------------------------------------------------
    # COMBINED MATCH CONTEXT
    # --------------------------------------------------

    @staticmethod
    def build_match_context(normalized_fixture, analytics):
        fixture = normalized_fixture.get("fixture") or {}

        innings = analytics.get("innings", [])

        sorted_deliveries = AnalyticsService._sort_deliveries(
            normalized_fixture.get("deliveries", [])
        )

        latest_delivery = (
            sorted_deliveries[-1]
            if sorted_deliveries else None
        )

        return {
            "fixture": fixture,
            "innings": innings,
            "chase_target": analytics.get("chase_target"),
            "latest_delivery": latest_delivery,
            "delivery_count": len(sorted_deliveries),
            "data_mode": fixture.get("data_mode"),
            "status": fixture.get("status"),
        }
