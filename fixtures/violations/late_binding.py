from collections.abc import Callable, Iterable


def build_sku_dispatchers_late_binding(
    skus: Iterable[str],
) -> list[Callable[[int], str]]:
    """Counterexample for PY-FUN-002: loop closure reads the final loop variable value.

    Every callback looks up the shared ``sku`` cell when invoked later, so all
    callbacks end up reporting only the last SKU from the loop.
    """
    callbacks: list[Callable[[int], str]] = []
    for sku in skus:

        def dispatch(boxes: int) -> str:
            return f"{sku}:{boxes}"

        callbacks.append(dispatch)
    return callbacks
