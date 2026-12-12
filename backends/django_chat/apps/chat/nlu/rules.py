import re

from apps.chat.nlu.models import Intent, NLUResult


class RuleBasedIntentDetector:
    """Detect clearly recognizable intents without AI inference."""

    GREETING_PATTERNS = (
        re.compile(r"^(halo|hai|hi|hello|hey)$"),
        re.compile(r"^(halo|hai|hi|hello|hey)\s+medchat$"),
        re.compile(r"^selamat\s+(pagi|siang|sore|malam)$"),
    )

    DATE_TIME_PATTERNS = (
        re.compile(r"\btanggal berapa (?:sekarang|hari ini)\b"),
        re.compile(r"\bhari apa (?:sekarang|hari ini)\b"),
        re.compile(r"\bjam berapa (?:sekarang|saat ini)\b"),
        re.compile(r"\bwhat (?:is the )?date (?:today|now)\b"),
        re.compile(r"\bwhat day is it\b"),
        re.compile(r"\bwhat time is it\b"),
        re.compile(r"\bcurrent date\b"),
        re.compile(r"\btoday'?s date\b"),
        re.compile(r"\bcurrent time\b"),
    )

    DOCTOR_PATTERNS = (
        r"\bdokter\b",
        r"\bdoctor(?:s)?\b",
        r"\bdr\.\b",
        r"\bgp\b",
        r"\bgeneral practitioner\b",
        r"\bgeneral practice\b",
        r"\bcardiologist\b",
        r"\bpediatrician\b",
        r"\bdermatologist\b",
        r"\bdentist\b",
        r"\bspesialis\b",
    )

    CLINIC_HOURS_PATTERNS = (
        r"\b(?:clinic|hospital|facility)\s+(?:opening|operating)\s+hours?\b",
        r"\bwhat time (?:does|do) (?:the )?(?:clinic|hospital)\s+(?:open|close)\b",
        r"\bwhen (?:does|do) (?:the )?(?:clinic|hospital)\s+(?:open|close)\b",
        r"\bjam operasional\b",
        r"\bjam buka\b",
        r"\bbuka sampai jam berapa\b",
        r"\bklinik\s+(?:buka|tutup)\b",
        r"\brumah sakit\s+(?:buka|tutup)\b",
        r"\b(?:klinik|rumah sakit)\s+(?:beroperasi|operasional)\b",
    )

    AVAILABILITY_PATTERNS = (
        r"\bavailable\b",
        r"\bketemu\b",
        r"\bbertemu\b",
        r"\bavailability\b",
        r"\btersedia\b",
        r"\bjadwal\b",
        r"\bpraktik\b",
        r"\bpractice\b",
        r"\bworking\b",
        r"\bon duty\b",
        r"\bbertugas\b",
        r"\bsiapa yang praktik\b",
    )

    def __init__(self):
        self._doctor_patterns = tuple(
            re.compile(pattern) for pattern in self.DOCTOR_PATTERNS
        )
        self._availability_patterns = tuple(
            re.compile(pattern) for pattern in self.AVAILABILITY_PATTERNS
        )
        self._clinic_hours_patterns = tuple(
            re.compile(pattern) for pattern in self.CLINIC_HOURS_PATTERNS
        )

    @staticmethod
    def normalize(message: str) -> str:
        """Normalize whitespace, case, and trailing punctuation."""

        normalized = message.strip().lower()
        normalized = re.sub(r"[.!?,;:]+$", "", normalized)
        return re.sub(r"\s+", " ", normalized)

    @staticmethod
    def _matches_any(patterns, message: str) -> bool:
        return any(pattern.search(message) for pattern in patterns)

    def _is_greeting(self, message: str) -> bool:
        return any(pattern.fullmatch(message) for pattern in self.GREETING_PATTERNS)

    def _is_date_time_question(self, message: str) -> bool:
        return self._matches_any(self.DATE_TIME_PATTERNS, message)

    def _is_doctor_availability_question(self, message: str) -> bool:
        has_doctor = self._matches_any(
            self._doctor_patterns,
            message,
        )

        has_availability = self._matches_any(
            self._availability_patterns,
            message,
        )

        return has_doctor and has_availability

    def _is_clinic_hours_question(self, message: str) -> bool:
        return self._matches_any(self._clinic_hours_patterns, message)

    def detect(self, message: str) -> NLUResult:
        """Classify a message using deterministic rules.

        Unrecognized messages are deferred to the AI provider.
        """

        if not isinstance(message, str) or not message.strip():
            return NLUResult(
                intent=Intent.UNKNOWN,
                confidence=0.0,
                requires_ai=True,
            )

        normalized = self.normalize(message)

        # 1. Greetings: handled directly without AI.
        if self._is_greeting(normalized):
            return NLUResult(
                intent=Intent.GREETING,
                confidence=1.0,
                requires_ai=False,
            )

        # 2. Detect healthcare service requests independently. A single
        # message may ask for both doctor availability and clinic hours.
        matched_intents = []
        if self._is_doctor_availability_question(normalized):
            matched_intents.append(Intent.FIND_AVAILABLE_DOCTORS)
        if self._is_clinic_hours_question(normalized):
            matched_intents.append(Intent.FIND_CLINIC_HOURS)

        if matched_intents:
            return NLUResult(
                intent=matched_intents[0],
                confidence=0.95,
                requires_ai=False,
                intents=tuple(matched_intents),
            )

        # 3. Current date and time: handled directly without AI.
        if self._is_date_time_question(normalized):
            return NLUResult(
                intent=Intent.DATE_TIME,
                confidence=1.0,
                requires_ai=False,
            )

        # 4. Everything else is eligible for AI processing.
        #
        # In particular, ordinary medical questions must reach the AI
        # provider rather than being classified as out of scope.
        return NLUResult(
            intent=Intent.UNKNOWN,
            confidence=0.0,
            requires_ai=True,
        )
