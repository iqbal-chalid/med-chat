from unittest import TestCase
from unittest.mock import Mock
from datetime import date

from apps.chat.nlu.engine import NLUEngine
from apps.chat.nlu.entity_extractors import EntityExtractor
from apps.chat.nlu.models import Intent, NLUResult
from apps.chat.nlu.rules import RuleBasedIntentDetector


class NLUEngineTests(TestCase):
    def setUp(self):
        self.intent_detector = Mock()
        self.entity_extractor = Mock()
        self.ml_predictor = Mock()

        # Entity extraction must return a dictionary by default.
        self.entity_extractor.extract.return_value = {}

        self.engine = NLUEngine(
            intent_detector=self.intent_detector,
            entity_extractor=self.entity_extractor,
            ml_predictor=self.ml_predictor,
        )

        self.unknown_result = NLUResult(
            intent=Intent.UNKNOWN,
            confidence=0.0,
            requires_ai=True,
        )

        self.intent_detector.detect.return_value = self.unknown_result

    def test_rule_based_detection_bypasses_ml(self):
        self.intent_detector.detect.return_value = NLUResult(
            intent=Intent.GREETING,
            confidence=1.0,
            requires_ai=False,
        )

        result = self.engine.process("Halo")

        self.assertEqual(result.intent, Intent.GREETING)
        self.assertEqual(result.confidence, 1.0)
        self.assertFalse(result.requires_ai)

        self.ml_predictor.assert_not_called()
        self.entity_extractor.extract.assert_not_called()

    def test_unknown_rule_result_invokes_ml_classifier(self):
        self.ml_predictor.return_value = {
            "intent": "OUT_OF_SCOPE_MEDICAL",
            "confidence": 0.85,
            "probabilities": {
                "GREETING": 0.05,
                "DATE_TIME": 0.03,
                "FIND_AVAILABLE_DOCTORS": 0.07,
                "OUT_OF_SCOPE_MEDICAL": 0.85,
            },
        }

        result = self.engine.process("What causes a headache?")

        self.ml_predictor.assert_called_once_with(
            "What causes a headache?", context=None
        )

        self.assertEqual(
            result.intent,
            Intent.OUT_OF_SCOPE_MEDICAL,
        )
        self.assertEqual(result.confidence, 0.85)
        self.assertTrue(result.requires_ai)

    def test_ml_can_classify_greeting(self):
        self.ml_predictor.return_value = {
            "intent": "GREETING",
            "confidence": 0.80,
            "probabilities": {},
        }

        result = self.engine.process("Good afternoon MedChat")

        self.assertEqual(result.intent, Intent.GREETING)
        self.assertEqual(result.confidence, 0.80)
        self.assertFalse(result.requires_ai)

    def test_ml_can_classify_date_time(self):
        self.ml_predictor.return_value = {
            "intent": "DATE_TIME",
            "confidence": 0.80,
            "probabilities": {},
        }

        result = self.engine.process("Tell me the current date")

        self.assertEqual(result.intent, Intent.DATE_TIME)
        self.assertEqual(result.confidence, 0.80)
        self.assertFalse(result.requires_ai)

        self.entity_extractor.extract.assert_called_once_with(
            "Tell me the current date"
        )

    def test_ml_can_classify_doctor_availability_and_extract_entities(self):
        expected_entities = {
            "specialty": "Pediatrics",
            "date": None,
            "facility_id": None,
        }

        self.ml_predictor.return_value = {
            "intent": "FIND_AVAILABLE_DOCTORS",
            "confidence": 0.90,
            "probabilities": {},
        }

        self.entity_extractor.extract.return_value = expected_entities

        result = self.engine.process("Please find a pediatrician")

        self.assertEqual(
            result.intent,
            Intent.FIND_AVAILABLE_DOCTORS,
        )
        self.assertEqual(result.confidence, 0.90)
        self.assertFalse(result.requires_ai)
        self.assertEqual(result.entities, expected_entities)

        self.entity_extractor.extract.assert_called_once_with(
            "Please find a pediatrician"
        )

    def test_conversation_context_is_forwarded_to_ml_classifier(self):
        self.ml_predictor.return_value = {
            "intent": "FIND_AVAILABLE_DOCTORS",
            "confidence": 0.88,
            "probabilities": {},
        }
        context = [
            {"role": "user", "content": "I need a cardiologist."},
            {"role": "assistant", "content": "For which date?"},
        ]

        result = self.engine.process("Besok please", context=context)

        self.assertEqual(result.intent, Intent.FIND_AVAILABLE_DOCTORS)
        self.ml_predictor.assert_called_once_with("Besok please", context=context)

    def test_low_confidence_prediction_returns_unknown(self):
        self.ml_predictor.return_value = {
            "intent": "GREETING",
            "confidence": 0.25,
            "probabilities": {},
        }

        result = self.engine.process("An unfamiliar message")

        self.assertEqual(result.intent, Intent.UNKNOWN)
        self.assertEqual(result.confidence, 0.25)
        self.assertTrue(result.requires_ai)

        self.entity_extractor.extract.assert_not_called()

    def test_ml_classifier_error_falls_back_to_ai(self):
        self.ml_predictor.side_effect = RuntimeError("Model loading failed")

        with self.assertLogs(
            "apps.chat.nlu.engine",
            level="ERROR",
        ):
            result = self.engine.process("An unfamiliar message")

        self.assertEqual(result.intent, Intent.UNKNOWN)
        self.assertEqual(result.confidence, 0.0)
        self.assertTrue(result.requires_ai)

    def test_empty_message_does_not_invoke_detectors(self):
        for message in ("", "   ", None):
            with self.subTest(message=message):
                result = self.engine.process(message)

                self.assertEqual(result.intent, Intent.UNKNOWN)
                self.assertEqual(result.confidence, 0.0)
                self.assertTrue(result.requires_ai)

        self.intent_detector.detect.assert_not_called()
        self.ml_predictor.assert_not_called()
        self.entity_extractor.extract.assert_not_called()


class RuleBasedMultiIntentTests(TestCase):
    def setUp(self):
        self.detector = RuleBasedIntentDetector()

    def test_detects_doctor_availability_and_clinic_hours_together(self):
        result = self.detector.detect(
            "Saya mau ketemu dokter umum hari ini. "
            "Klinik buka sampai jam berapa?"
        )

        self.assertEqual(
            result.detected_intents,
            (Intent.FIND_AVAILABLE_DOCTORS, Intent.FIND_CLINIC_HOURS),
        )
        self.assertFalse(result.requires_ai)

    def test_detects_clinic_hours_without_doctor_availability(self):
        result = self.detector.detect("Klinik buka sampai jam berapa?")

        self.assertEqual(result.intent, Intent.FIND_CLINIC_HOURS)
        self.assertEqual(result.detected_intents, (Intent.FIND_CLINIC_HOURS,))
        self.assertFalse(result.requires_ai)

    def test_detects_english_operating_hours(self):
        result = self.detector.detect("What are the clinic operating hours?")

        self.assertEqual(result.intent, Intent.FIND_CLINIC_HOURS)


class EntityExtractorRelativeWeekTests(TestCase):
    def setUp(self):
        self.extractor = EntityExtractor(
            today_provider=lambda: date(2026, 12, 12)
        )

    def test_bare_minggu_depan_is_not_interpreted_as_sunday(self):
        self.assertIsNone(self.extractor.extract_date("minggu depan"))

    def test_minggu_depan_extracts_next_calendar_week_range(self):
        self.assertEqual(
            self.extractor.extract_date_range("minggu depan"),
            {
                "start_date": "2026-12-14",
                "end_date": "2026-12-20",
                "label": "minggu depan",
            },
        )

    def test_named_weekday_with_minggu_depan_remains_a_single_date(self):
        self.assertIsNone(self.extractor.extract_date_range("minggu depan Senin"))
        self.assertEqual(
            self.extractor.extract_date("minggu depan Senin"),
            "2026-12-21",
        )

    def test_besok_still_resolves_to_tomorrow(self):
        self.assertEqual(
            self.extractor.extract_date("besok"),
            "2026-12-13",
        )

    def test_plain_minggu_can_still_mean_sunday(self):
        self.assertEqual(
            self.extractor.extract_date("hari minggu"),
            "2026-12-13",
        )

    def test_bulan_depan_extracts_next_calendar_month_across_year_boundary(self):
        self.assertEqual(
            self.extractor.extract_date_range("untuk bulan depan"),
            {
                "start_date": "2027-01-01",
                "end_date": "2027-01-31",
                "label": "bulan depan",
            },
        )

    def test_next_month_extracts_english_calendar_month(self):
        self.assertEqual(
            self.extractor.extract_date_range("next month"),
            {
                "start_date": "2027-01-01",
                "end_date": "2027-01-31",
                "label": "next month",
            },
        )

    def test_bulan_ini_extracts_current_calendar_month(self):
        self.assertEqual(
            self.extractor.extract_date_range("bulan ini"),
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
                "label": "bulan ini",
            },
        )

    def test_next_month_calculates_february_in_a_new_year(self):
        extractor = EntityExtractor(today_provider=lambda: date(2027, 1, 19))
        self.assertEqual(
            extractor.extract_date_range("bulan depan"),
            {
                "start_date": "2027-02-01",
                "end_date": "2027-02-28",
                "label": "bulan depan",
            },
        )


class MultilingualClassifierIntegrationTests(TestCase):
    def test_runtime_serialization_includes_context_and_current_message(self):
        from apps.chat.nlu.ml.classifier import build_conversation_text

        actual = build_conversation_text(
            "Besok please",
            [
                {"role": "user", "content": "I need a pediatrician."},
                {"role": "assistant", "content": "For which date?"},
            ],
        )

        self.assertEqual(
            actual,
            "USER: I need a pediatrician.\n"
            "ASSISTANT: For which date?\n"
            "CURRENT_USER: Besok please",
        )

    def test_runtime_multilingual_model_classifies_code_switched_request(self):
        from apps.chat.nlu.ml.classifier import predict_intent

        prediction = predict_intent("Besok ada doctor yang available?")

        self.assertEqual(prediction["intent"], "FIND_AVAILABLE_DOCTORS")
        self.assertGreaterEqual(prediction["confidence"], 0.30)
