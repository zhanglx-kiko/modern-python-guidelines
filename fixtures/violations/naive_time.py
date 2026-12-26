from datetime import datetime


def naive_local_timestamp_bug() -> datetime:
    """Counterexample for PY-TIM-001: returns timezone-naive ``datetime.now()``."""
    return datetime.now()
