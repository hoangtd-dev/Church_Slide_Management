"""Chia các câu của một section thành nhóm slide bằng quy hoạch động (spec mục 5.3)."""

from dataclasses import dataclass

from app.domain.layout import LayoutSettings
from app.domain.measure import TextMeasurer

# (số nhóm, số nhóm chỉ 1 câu, tổng bình phương số dòng) - so sánh từ điển.
_Cost = tuple[int, int, int]


@dataclass(frozen=True)
class SplitResult:
    groups: list[tuple[int, int]]  # các đoạn [start, end)
    size: int
    forced: bool = False  # có câu đơn lẻ vẫn vượt giới hạn dòng ở cỡ nhỏ nhất


def is_valid_group(line_counts: list[int], settings: LayoutSettings) -> bool:
    if sum(line_counts) > settings.lyrics_max_lines:
        return False
    wrapped = any(count > 1 for count in line_counts)
    return not wrapped or len(line_counts) <= settings.lyrics_max_sentences_when_wrapped


def partition(
    line_counts: list[int], settings: LayoutSettings, *, allow_oversized: bool = False
) -> list[tuple[int, int]] | None:
    """Phân hoạch tối ưu; None nếu không có phân hoạch hợp lệ."""
    n = len(line_counts)
    best: list[tuple[_Cost, list[tuple[int, int]]] | None] = [None] * (n + 1)
    best[n] = ((0, 0, 0), [])

    for start in range(n - 1, -1, -1):
        for end in range(start + 1, n + 1):
            group = line_counts[start:end]
            oversized_single = allow_oversized and len(group) == 1
            if not (is_valid_group(group, settings) or oversized_single):
                continue
            rest = best[end]
            if rest is None:
                continue
            (count, singles, squares), groups = rest
            cost = (
                count + 1,
                singles + int(n > 1 and len(group) == 1),
                squares + sum(group) ** 2,
            )
            current = best[start]
            if current is None or cost < current[0]:
                best[start] = (cost, [(start, end), *groups])

    result = best[0]
    return None if result is None else result[1]


def split_section(
    lines: list[str], measurer: TextMeasurer, settings: LayoutSettings
) -> SplitResult:
    """Thử cỡ chữ lớn trước; chỉ hạ cỡ khi không chia được."""
    counts: list[int] = []
    for size in settings.lyrics_sizes:
        counts = [measurer.line_count(line, size, settings.lyrics_cx) for line in lines]
        if (groups := partition(counts, settings)) is not None:
            return SplitResult(groups, size)

    groups = partition(counts, settings, allow_oversized=True)
    assert groups is not None  # luôn tồn tại: mỗi câu một nhóm
    return SplitResult(groups, settings.lyrics_sizes[-1], forced=True)
