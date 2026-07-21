from typing import Any, Dict, List, Optional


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
