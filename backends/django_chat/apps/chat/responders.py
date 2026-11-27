class SimpleResponder:
    """
    A simple automatic responder for Phase 1.

    This responder will eventually be replaced or complemented
    by AI and rule-based responders.
    """

    def generate_response(self, message: str) -> str:
        return (
            "Thank you for your message. "
            "Your message has been received. "
            "The AI assistant is not yet connected."
        )
