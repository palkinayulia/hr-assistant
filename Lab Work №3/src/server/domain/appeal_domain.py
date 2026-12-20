from ..schemas import AIResult


class AppealDomainService:

    def requires_escalation(
        self,
        result: AIResult
    ) -> bool:

        return (
            not result.is_valid
            or not result.answer
            or not result.sources
        )
