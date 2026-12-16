from unittest import TestCase
from unittest.mock import Mock

from apps.chat.coordination.coordinator import ConversationCoordinator
from apps.chat.nlu.models import Intent, NLUResult


class ConversationCoordinatorNLUContextTests(TestCase):
    def test_passes_prior_turns_to_nlu_classifier(self):
        nlu_engine = Mock()
        nlu_engine.process.return_value = NLUResult(
            intent=Intent.UNKNOWN,
            confidence=0.0,
            requires_ai=True,
        )
        responder = Mock()
        responder.generate_response.return_value = "AI response"
        responder_factory = Mock(return_value=responder)
        coordinator = ConversationCoordinator(
            nlu_engine=nlu_engine,
            responder_factory=responder_factory,
        )
        messages = [
            {"role": "user", "content": "I need a pediatrician."},
            {"role": "assistant", "content": "For which date?"},
            {"role": "user", "content": "Besok please."},
        ]

        response = coordinator.process(messages)

        self.assertEqual(response, "AI response")
        nlu_engine.process.assert_called_once_with(
            "Besok please.",
            context=messages[:2],
        )
        responder.generate_response.assert_called_once_with(messages)
