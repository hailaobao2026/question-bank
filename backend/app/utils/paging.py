from typing import Any, Dict, List, Optional, Union


def page_params(current: Optional[int], size: Optional[int]) -> tuple[int, int, int]:
    page = 1 if not current or current < 1 else current
    page_size = 10 if not size or size < 1 else min(size, 100)
    offset = (page - 1) * page_size
    return page, page_size, offset


def page_result(records: List[Any], total: int, current: int, size: int) -> Dict[str, Any]:
    return {
        "records": records,
        "total": total,
        "current": current,
        "size": size,
    }


def empty_to_none(value: Any) -> Any:
    """Treat blank query values as omitted filters."""
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    return value


def parse_optional_int(value: Any) -> Optional[int]:
    value = empty_to_none(value)
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"invalid integer value: {value!r}")


def parse_optional_str(value: Any) -> Optional[str]:
    value = empty_to_none(value)
    if value is None:
        return None
    return str(value).strip()


def has_pagination(current: Any, size: Any) -> bool:
    return empty_to_none(current) is not None or empty_to_none(size) is not None
