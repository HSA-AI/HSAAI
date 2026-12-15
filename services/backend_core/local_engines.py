"""HSAAI Enterprise Local Neural Inference."""

from functools import lru_cache


@lru_cache(maxsize=1)
def _dialogue():
    from hsaai.original_dialogue import OriginalDialogue
    return OriginalDialogue()


@lru_cache(maxsize=1)
def _intent():
    from hsaai.neural_intent import NeuralIntent
    return NeuralIntent()


def dialogue(message: str) -> dict:
    return _dialogue().respond(message)


def intent(message: str) -> dict:
    result = _intent().predict(message)

    if result.get("execute") is not False:
        raise ValueError("Intent must remain advisory")

    return result
