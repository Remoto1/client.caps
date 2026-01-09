# services/ai_analysis.py
from datetime import datetime, timedelta


class AIAnalysis:
    """
    Rule-based AI for athlete sessions.

    Uses app.config thresholds and simple pattern rules to detect:
    - High heart rate
    - High fatigue
    - High session load
    - Overtraining patterns over recent days
    """

    def __init__(self, config):
        # config is app.config (mapping)
        # Heart rate thresholds (bpm)
        self.HEARTRATE_HIGH = int(config.get("HEARTRATE_HIGH", 180))
        self.HEARTRATE_MODERATE = int(config.get("HEARTRATE_MODERATE", 160))
        self.HEARTRATE_LOW = int(config.get("HEARTRATE_LOW", 50))

        # Fatigue thresholds (1–10 scale)
        self.FATIGUE_HIGH = float(config.get("FATIGUE_HIGH", 8.5))
        self.FATIGUE_MODERATE = float(config.get("FATIGUE_MODERATE", 6.5))
        self.FATIGUE_LOW = float(config.get("FATIGUE_LOW", 3.0))

        # Session load (minutes or load index)
        self.SESSION_LOAD_HIGH = int(config.get("SESSION_LOAD_HIGH", 120))
        self.SESSION_LOAD_MODERATE = int(config.get("SESSION_LOAD_MODERATE", 60))

        # Overtraining pattern windows
        self.RECENT_DAYS_WINDOW = int(config.get("RECENT_DAYS_WINDOW", 7))
        self.HIGH_FATIGUE_RUN = int(config.get("HIGH_FATIGUE_RUN", 3))
        self.HIGH_HR_RUN = int(config.get("HIGH_HR_RUN", 3))

    # ---------- SINGLE SESSION ANALYSIS ----------

    def analyze_session(self, session, recent_history):
        """
        Analyze a single session with recent history.

        session: dict for the new session
        recent_history: list of previous sessions (newest first)
        """
        heart_rate = int(session.get("heart_rate", 0))
        duration = int(session.get("duration", 0))
        fatigue = float(session.get("fatigue_level", 0))
        timestamp = session.get("timestamp") or datetime.utcnow()

        alerts = []
        risk_score = 0

        # 1. Heart rate rules
        if heart_rate >= self.HEARTRATE_HIGH:
            alerts.append(
                "Heart rate is in the high‑risk zone; end the session, cool down, and monitor for symptoms."
            )
            risk_score += 3
        elif heart_rate >= self.HEARTRATE_MODERATE:
            alerts.append(
                "Heart rate is elevated; reduce intensity and ensure adequate hydration and recovery."
            )
            risk_score += 2
        elif 0 < heart_rate <= self.HEARTRATE_LOW:
            alerts.append(
                "Heart rate is unusually low; verify measurement and consult staff if this persists."
            )
            risk_score += 2

        # 2. Fatigue rules
        if fatigue >= self.FATIGUE_HIGH:
            alerts.append(
                "Self‑reported fatigue is very high; strong recommendation for rest or low‑intensity recovery."
            )
            risk_score += 3
        elif fatigue >= self.FATIGUE_MODERATE:
            alerts.append(
                "Moderate fatigue reported; consider lighter training or additional recovery."
            )
            risk_score += 1
        elif fatigue <= self.FATIGUE_LOW and fatigue > 0:
            alerts.append(
                "Fatigue is very low; athlete may be ready for higher‑intensity sessions if appropriate."
            )

        # 3. Session load (simple: duration)
        if duration >= self.SESSION_LOAD_HIGH:
            alerts.append(
                "Session length is high; ensure proper cool‑down and plan extra recovery time."
            )
            risk_score += 2
        elif duration >= self.SESSION_LOAD_MODERATE:
            risk_score += 1

        # 4. Recent pattern analysis
        pattern_alerts, pattern_risk = self._analyze_recent_pattern(
            session, recent_history
        )
        alerts.extend(pattern_alerts)
        risk_score += pattern_risk

        # Overall risk flag
        is_flagged = risk_score >= 3

        if is_flagged:
            message = (
                "Session flagged for possible overtraining or elevated risk. "
                "Please review the alerts and adjust upcoming training."
            )
        else:
            message = "Session is within the current safety thresholds."

        return {
            "alerts": alerts,
            "risk_score": risk_score,
            "is_flagged": is_flagged,
            "message": message,
            "timestamp": timestamp,
        }

    def _analyze_recent_pattern(self, session, recent_history):
        """Look for overtraining patterns across recent sessions."""
        alerts = []
        risk = 0

        # Build a combined list including the new session
        all_sessions = [session] + (recent_history or [])
        # Only keep sessions in the last N days
        now = datetime.utcnow()
        window_start = now - timedelta(days=self.RECENT_DAYS_WINDOW)
        window_sessions = []
        for s in all_sessions:
            ts = s.get("timestamp") or now
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts)
                except Exception:
                    ts = now
            if ts >= window_start:
                window_sessions.append({**s, "timestamp": ts})

        if not window_sessions:
            return alerts, risk

        # Count high fatigue and high HR sessions
        high_fatigue_days = sum(
            1
            for s in window_sessions
            if float(s.get("fatigue_level", 0)) >= self.FATIGUE_HIGH
        )
        high_hr_days = sum(
            1
            for s in window_sessions
            if int(s.get("heart_rate", 0)) >= self.HEARTRATE_HIGH
        )

        # Simple overtraining indicators
        if high_fatigue_days >= self.HIGH_FATIGUE_RUN:
            alerts.append(
                "Multiple sessions in the last week reported very high fatigue; risk of overtraining is elevated."
            )
            risk += 3

        if high_hr_days >= self.HIGH_HR_RUN:
            alerts.append(
                "Several recent sessions used very high heart‑rate zones; review the training plan and recovery."
            )
            risk += 2

        # Check for sudden jump in duration vs previous average
        durations = [int(s.get("duration", 0)) for s in window_sessions]
        if durations:
            avg_duration = sum(durations) / max(len(durations), 1)
            if session.get("duration", 0) >= avg_duration * 1.5 and avg_duration > 0:
                alerts.append(
                    "Today's session duration is much higher than your recent average; introduce this volume gradually."
                )
                risk += 2

        return alerts, risk

    # ---------- RECOMMENDATIONS AGGREGATION ----------

    def get_recommendations(self, stats, analyses):
        """
        Build high‑level recommendations for the athlete.

        stats: aggregated values from TrainingSession.get_athlete_stats
        analyses: list of analysis dicts from analyze_session
        """
        recommendations = []

        avg_hr = stats.get("avg_heart_rate", 0) or 0
        avg_fatigue = stats.get("avg_fatigue", 0) or 0
        weekly_sessions = stats.get("weekly_sessions", 0) or 0

        # Heart rate trend
        if avg_hr >= self.HEARTRATE_HIGH:
            recommendations.append({
                "title": "Very high average heart rate",
                "description": "Your average heart rate is in a high‑risk zone over recent sessions.",
                "action": "Schedule a check‑up and reduce intensity until cleared by staff.",
                "priority": "high",
            })
        elif avg_hr >= self.HEARTRATE_MODERATE:
            recommendations.append({
                "title": "Elevated cardiovascular load",
                "description": "Average heart rate is elevated; training load may be aggressive.",
                "action": "Insert at least one low‑intensity or recovery session in the next week.",
                "priority": "medium",
            })

        # Fatigue trend
        if avg_fatigue >= self.FATIGUE_HIGH:
            recommendations.append({
                "title": "Severe fatigue trend",
                "description": "Recent sessions show very high fatigue, increasing injury risk.",
                "action": "Plan 1–2 full rest days and reduce intensity for the next micro‑cycle.",
                "priority": "high",
            })
        elif avg_fatigue >= self.FATIGUE_MODERATE:
            recommendations.append({
                "title": "Accumulating tiredness",
                "description": "You are consistently reporting moderate fatigue.",
                "action": "Shorten high‑intensity sessions and emphasize sleep and recovery.",
                "priority": "medium",
            })

        # Training frequency
        if weekly_sessions < 2:
            recommendations.append({
                "title": "Low training frequency",
                "description": "Training frequency is below the recommended level for steady progress.",
                "action": "Aim for at least 2–3 structured sessions per week if medically appropriate.",
                "priority": "low",
            })

        # Latest flagged session
        if analyses:
            last = analyses[-1]
            if last.get("is_flagged"):
                recommendations.append({
                    "title": "Recent flagged session",
                    "description": last.get("message", "A recent session was flagged for potential risk."),
                    "action": "Review this session with a coach and adjust the upcoming plan.",
                    "priority": "high",
                })

        return recommendations
