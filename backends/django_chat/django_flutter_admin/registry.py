"""Explicit registry for safe custom-form submission handlers."""

FORM_HANDLERS = {}


def register_form_handler(name):
    """Register a trusted server-side handler for a custom form action."""
    def decorator(func):
        if name in FORM_HANDLERS:
            raise ValueError(f"A Flutter Admin form handler named {name!r} is already registered.")
        FORM_HANDLERS[name] = func
        return func
    return decorator
