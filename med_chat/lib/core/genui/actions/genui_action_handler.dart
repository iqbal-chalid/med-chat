typedef GenUiActionCallback = void Function(String action, Object? value);

/// Routes component events to the feature that owns the current interaction.
/// GENUI components cannot execute arbitrary backend-provided code.
class GenUiActionHandler {
  const GenUiActionHandler(this._callback);

  final GenUiActionCallback _callback;

  void dispatch(String action, [Object? value]) {
    const allowedActions = {
      'select_specialty',
      'select_doctor',
      'select_date',
      'select_time_slot',
      'confirm_booking',
    };
    if (!allowedActions.contains(action)) return;
    _callback(action, value);
  }
}
