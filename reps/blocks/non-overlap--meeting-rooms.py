"""Fewest rooms for overlapping meetings

id: non-overlap--meeting-rooms
variant of: non-overlap
order: 440
patterns: intervals, greedy
needs: merge-intervals
minutes: 5
problem: meeting-rooms-ii

shape: Same sort by start and walk, but an overlap no longer means dropping a meeting: it means opening another
room. So instead of one `prevEnd`, keep the end time of every room in use, in a min-heap. For each meeting, the
room that frees up first is the only one worth checking: if it's free by the time this meeting starts, reuse it,
otherwise open a new room. The rooms left in the heap at the end are the rooms needed.

key lines:
- `intervals.sort()` puts the meetings in order of start, as in the base.
- `if minHeap and minHeap[0] <= start: heapq.heappop(minHeap)`: the earliest-ending room is free, so this meeting
  takes it over. `<=` because a meeting ending at 10 frees its room for one starting at 10.
- `heapq.heappush(minHeap, end)` for every meeting: its room is busy until `end`.
- `return len(minHeap)`: each room is in the heap exactly once.

mistakes:
- Pasting the base, with one `prevEnd`, counts the meetings you would cancel, not rooms: [[1, 5], [2, 6], [3, 7]]
  gives 2, but all three overlap, so they need 3 rooms. Remember every room's end, not only one.
- Checking the room you opened last (a plain list's `rooms[-1]`) instead of the one that frees up first misses a
  free room: in [[1, 3], [2, 10], [4, 5]] the room from [1, 3] is free at 4, but the last one opened is busy until
  10. The heap's `minHeap[0]` is always the earliest end.
- Using `<` instead of `<=` keeps a room busy at the moment its meeting ends: [[1, 5], [5, 10]] needs only 1 room.
- Skipping the sort lets a later meeting be placed first: [[5, 10], [1, 5]] needs 1 room, but unsorted it takes 2.
"""
import heapq


# --- task ---
def min_meeting_rooms(intervals: list[list[int]]) -> int:
    """Each [start, end] in intervals is a meeting (start < end), in any order; the list may be empty. A room holds
    one meeting at a time, and a meeting ending at time t leaves its room free for one starting at t. Return the
    fewest rooms that fit all the meetings. Example: [[0, 30], [5, 10], [15, 20]] gives 2."""
    intervals.sort()
    minHeap = []  # end times of the rooms in use
    for start, end in intervals:
        if minHeap and minHeap[0] <= start:
            heapq.heappop(minHeap)
        heapq.heappush(minHeap, end)
    return len(minHeap)


if __name__ == "__main__":
    assert min_meeting_rooms([[0, 30], [5, 10], [15, 20]]) == 2
    assert min_meeting_rooms([[7, 10], [2, 4]]) == 1
    assert min_meeting_rooms([]) == 0
    assert min_meeting_rooms([[1, 5]]) == 1
    assert min_meeting_rooms([[1, 5], [5, 10]]) == 1  # the room frees up exactly when the next meeting starts
    assert min_meeting_rooms([[1, 5], [2, 6], [3, 7]]) == 3  # all three at once
    assert min_meeting_rooms([[1, 3], [2, 10], [4, 5]]) == 2  # the first room frees up before the second
    assert min_meeting_rooms([[1, 3], [2, 4], [3, 5], [4, 6]]) == 2  # two rooms, each reused
    assert min_meeting_rooms([[5, 10], [1, 5], [1, 5]]) == 2  # unsorted, with duplicates
    assert min_meeting_rooms([[1, 2], [1, 2], [1, 2]]) == 3
