"""Flow identification engine: maps statuses to workflow stages."""


class FlowEngine:
    STAGE_ORDER = ["Intake", "Planning", "Build", "Review", "Test", "Deploy", "Done"]

    def __init__(self, stage_mapping: dict[str, list[str]]):
        self._mapping = stage_mapping
        # Build reverse lookup: status_lower -> stage
        self._reverse: dict[str, str] = {}
        for stage, statuses in stage_mapping.items():
            for s in statuses:
                self._reverse[s.lower()] = stage

    def map_status_to_stage(self, status: str) -> str:
        return self._reverse.get(status.lower(), "Intake")

    def get_stage_order(self) -> list[str]:
        return list(self.STAGE_ORDER)

    def get_stage_index(self, stage: str) -> int:
        try:
            return self.STAGE_ORDER.index(stage)
        except ValueError:
            return 0

    def is_completed(self, stage: str) -> bool:
        return stage == "Done"

    def get_bottleneck(self, stage_counts: dict[str, int]) -> str | None:
        """Return the non-Done stage with the most items (excluding Intake)."""
        active = {
            k: v for k, v in stage_counts.items()
            if k not in ("Done", "Intake") and v > 0
        }
        if not active:
            return None
        return max(active, key=active.get)  # type: ignore[arg-type]
