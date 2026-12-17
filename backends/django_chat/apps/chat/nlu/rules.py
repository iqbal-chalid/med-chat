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
        r"\bdr\.",
        r"\bgp\b",
        r"\bgeneral practitioner\b",
        r"\bgeneral practice\b",
        r"\bcardiolog(?:y|ist)\b",
        r"\bpediatric(?:s|ian)\b",
        r"\bpaediatric(?:s|ian)\b",
        r"\bdermatolog(?:y|ist)\b",
        r"\bdentist\b",
        r"\bspesialis\b",
        r"\binternist\b",
        r"\bneurolog(?:y|ist)\b",
        r"\bsurgeon\b",
        r"\bobgyn\b",
    )

    DOCTOR_SEEKING_PATTERNS = (
        r"\bi need\b",
        r"\bi want\b",
        r"\bi would like\b",
        r"\bi am looking for\b",
        r"\bi'm looking for\b",
        r"\bfind me\b",
        r"\blooking for\b",
        r"\bbook\b",
        r"\bsee a\b",
        r"\bconsult\b",
        r"\bneed a\b",
        r"\bwant a\b",
        r"\bsaya butuh\b",
        r"\bsaya mencari\b",
        r"\bsaya ingin\b",
        # Common Indonesian ways to express an intention to visit a doctor.
        # These are safe when paired with a doctor/specialty mention because
        # _is_doctor_availability_question checks for that separately.
        r"\bsaya mau\b",
        r"\bmau ke\b",
        r"\bingin ke\b",
        r"\bingin periksa\b",
        r"\bperiksa ke\b",
        r"\bberobat ke\b",
        r"\bcari(?:kan)?\b",
        r"\bbutuh\b",
        r"\bingin bertemu\b",
        r"\bmau bertemu\b",
        r"\bmau konsultasi\b",
    )

    PHARMACY_HOURS_PATTERNS = (
        r"\b(?:pharmacy|drugstore)\s+(?:opening|operating)\s+hours?\b",
        r"\bwhat time (?:does|do) (?:the )?(?:pharmacy|drugstore)\s+(?:open|close)\b",
        r"\bwhen (?:does|do) (?:the )?(?:pharmacy|drugstore)\s+(?:open|close)\b",
        r"\bjam buka apotek\b",
        r"\bjam operasional apotek\b",
        r"\bapotek\s+(?:buka|tutup)\b",
        r"\bapotek buka jam berapa\b",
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

    NEXT_AVAILABILITY_PATTERNS = (
        r"\badanya\s+kapan\b",
        r"\bkapan\s+(?:dokter\s+)?(?:tersedia|ada)\b",
        r"\bjadwal\s+terdekat\b",
        r"\bnext\s+available\b",
        r"\bearliest\s+availability\b",
        r"\bwhen\s+(?:is|are)\s+the\s+next\b",
    )

    AVAILABILITY_PATTERNS = (
        r"\bavailable\b",
        # "ada dokter ...?" is a direct availability question in Indonesian.
        # The doctor keyword is checked separately, so unrelated uses of "ada"
        # do not become healthcare availability requests.
        r"\bada\b",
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
        self._doctor_seeking_patterns = tuple(
            re.compile(pattern) for pattern in self.DOCTOR_SEEKING_PATTERNS
        )
        self._availability_patterns = tuple(
            re.compile(pattern) for pattern in self.AVAILABILITY_PATTERNS
        )
        self._next_availability_patterns = tuple(
            re.compile(pattern) for pattern in self.NEXT_AVAILABILITY_PATTERNS
        )
        self._pharmacy_hours_patterns = tuple(
            re.compile(pattern) for pattern in self.PHARMACY_HOURS_PATTERNS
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

        if not has_doctor:
            return False

        has_availability = self._matches_any(
            self._availability_patterns,
            message,
        )

        has_seeking_expression = self._matches_any(
            self._doctor_seeking_patterns,
            message,
        )

        return has_availability or has_seeking_expression

    def _is_pharmacy_hours_question(self, message: str) -> bool:
        return self._matches_any(self._pharmacy_hours_patterns, message)

    def _is_clinic_hours_question(self, message: str) -> bool:
        return self._matches_any(
            self._clinic_hours_patterns,
            message,
        )

    def detect(self, message: str) -> NLUResult:
        """Classify a message using deterministic rules."""

        if not isinstance(message, str) or not message.strip():
            return NLUResult(
                intent=Intent.UNKNOWN,
                confidence=0.0,
                requires_ai=True,
            )

        normalized = self.normalize(message)

        # 1. Greetings
        if self._is_greeting(normalized):
            return NLUResult(
                intent=Intent.GREETING,
                confidence=1.0,
                requires_ai=False,
            )

        # 2. Healthcare service requests
        matched_intents = []

        has_doctor = self._matches_any(self._doctor_patterns, normalized)
        asks_for_next_availability = self._matches_any(
            self._next_availability_patterns, normalized
        )
        if has_doctor and asks_for_next_availability:
            return NLUResult(
                intent=Intent.FIND_NEXT_AVAILABLE_DOCTOR,
                confidence=0.99,
                requires_ai=False,
            )

        if self._is_doctor_availability_question(normalized):
            matched_intents.append(Intent.FIND_AVAILABLE_DOCTORS)

        if self._is_pharmacy_hours_question(normalized):
            matched_intents.append(Intent.FIND_PHARMACY_HOURS)

        if self._is_clinic_hours_question(normalized):
            matched_intents.append(Intent.FIND_CLINIC_HOURS)

        if matched_intents:
            return NLUResult(
                intent=matched_intents[0],
                confidence=0.95,
                requires_ai=False,
                intents=tuple(matched_intents),
            )

        # 3. Date and time questions
        if self._is_date_time_question(normalized):
            return NLUResult(
                intent=Intent.DATE_TIME,
                confidence=1.0,
                requires_ai=False,
            )

        # 4. Everything else goes through the ML/AI pipeline
        return NLUResult(
            intent=Intent.UNKNOWN,
            confidence=0.0,
            requires_ai=True,
        )
