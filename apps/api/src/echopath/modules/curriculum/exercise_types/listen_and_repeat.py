from echopath.modules.curriculum.exercise_types.common import AudioSpec, PayloadModel


class ListenAndRepeatPayload(PayloadModel):
    """Hear one phrase and say it back."""

    audio: AudioSpec
    show_text: bool = True
