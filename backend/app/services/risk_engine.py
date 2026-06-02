"""Risk scoring engine: identifies at-risk work items based on transparent rules."""

from datetime import datetime


class RiskEngine:
    """Score work items 0-100 based on configurable risk factors."""

    RISK_WEIGHTS = {
        "overdue": 30,
        "blocked": 25,
        "status_stagnation": 20,
        "no_assignee": 10,
        "no_due_date": 5,
        "high_priority_slow": 10,
    }

    def score(self, item: dict) -> tuple[float, list[str]]:
        score = 0.0
        factors: list[str] = []
        now = datetime.utcnow()
        status = item.get("status", "").lower()
        is_done = status in ("done", "closed", "resolved", "released")

        if is_done:
            return 0.0, []

        # Overdue: past due date
        due_date = item.get("due_date")
        if due_date:
            if isinstance(due_date, str):
                try:
                    due_date = datetime.fromisoformat(due_date.replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    due_date = None
            if due_date and hasattr(due_date, "replace"):
                due_naive = due_date.replace(tzinfo=None) if due_date.tzinfo else due_date
                if due_naive < now:
                    days_over = (now - due_naive).days
                    score += self.RISK_WEIGHTS["overdue"]
                    factors.append(f"overdue_by_{days_over}_days")

        # Blocked status
        if "block" in status:
            score += self.RISK_WEIGHTS["blocked"]
            factors.append("blocked")

        # Status stagnation: updated > 14 days ago and not done
        updated = item.get("updated_at")
        if updated:
            if isinstance(updated, str):
                try:
                    updated = datetime.fromisoformat(updated.replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    updated = None
            if updated and hasattr(updated, "replace"):
                upd_naive = updated.replace(tzinfo=None) if updated.tzinfo else updated
                stale_days = (now - upd_naive).days
                if stale_days > 14:
                    score += self.RISK_WEIGHTS["status_stagnation"]
                    factors.append(f"stagnant_{stale_days}_days")

        # No assignee
        if not item.get("assignee"):
            score += self.RISK_WEIGHTS["no_assignee"]
            factors.append("unassigned")

        # No due date
        if not item.get("due_date"):
            score += self.RISK_WEIGHTS["no_due_date"]
            factors.append("no_due_date")

        # High priority but slow progress
        priority = (item.get("priority") or "").lower()
        if priority in ("critical", "high") and status in ("backlog", "to do", "open", "new"):
            score += self.RISK_WEIGHTS["high_priority_slow"]
            factors.append("high_priority_not_started")

        return min(score, 100.0), factors

    @staticmethod
    def severity_label(score: float) -> str:
        if score >= 60:
            return "critical"
        if score >= 40:
            return "high"
        if score >= 20:
            return "medium"
        return "low"
