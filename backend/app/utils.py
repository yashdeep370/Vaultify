import datetime

def utcnow() -> datetime.datetime:
    """Naive UTC timestamp. DB columns store naive UTC datetimes, so we strip tzinfo."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
