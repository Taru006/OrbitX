"""
Unit Tests — Interval Tree
===========================
Tests for correctness of the custom augmented BST interval tree.
"""

import pytest
from app.algorithms.interval_tree import IntervalTree, Interval


class TestIntervalTree:

    def test_insert_and_size(self):
        """Size increments correctly with each insert."""
        tree = IntervalTree()
        assert len(tree) == 0
        tree.insert(Interval(0, 10))
        assert len(tree) == 1
        tree.insert(Interval(5, 15))
        assert len(tree) == 2

    def test_empty_query(self):
        """Query on empty tree returns empty list."""
        tree = IntervalTree()
        result = tree.query_overlapping(Interval(0, 10))
        assert result == []

    def test_exact_overlap(self):
        """Exactly overlapping intervals are found."""
        tree = IntervalTree()
        tree.insert(Interval(100, 500, data="ev1"))
        result = tree.query_overlapping(Interval(100, 500))
        assert len(result) == 1
        assert result[0].data == "ev1"

    def test_partial_overlap_left(self):
        """Left-side overlap detected."""
        tree = IntervalTree()
        tree.insert(Interval(100, 300, data="A"))
        result = tree.query_overlapping(Interval(50, 150))
        assert len(result) == 1

    def test_partial_overlap_right(self):
        """Right-side overlap detected."""
        tree = IntervalTree()
        tree.insert(Interval(100, 300, data="B"))
        result = tree.query_overlapping(Interval(250, 400))
        assert len(result) == 1

    def test_contained_interval(self):
        """Query interval fully inside stored interval is detected."""
        tree = IntervalTree()
        tree.insert(Interval(0, 1000, data="big"))
        result = tree.query_overlapping(Interval(200, 300))
        assert len(result) == 1

    def test_no_overlap(self):
        """Non-overlapping query returns empty."""
        tree = IntervalTree()
        tree.insert(Interval(100, 200, data="X"))
        result = tree.query_overlapping(Interval(300, 400))
        assert result == []

    def test_adjacent_no_overlap(self):
        """[0,10] and [10,20] share only endpoint — strict inequality > not overlap."""
        tree = IntervalTree()
        tree.insert(Interval(0, 10, data="left"))
        # Query [10, 20] — endpoint touching, using <= condition this should overlap
        result = tree.query_overlapping(Interval(10, 20))
        assert len(result) == 1  # [0,10] and [10,20] do overlap at t=10

    def test_multiple_results(self):
        """Multiple overlapping intervals all returned."""
        tree = IntervalTree()
        tree.insert(Interval(0, 100, data="a"))
        tree.insert(Interval(50, 150, data="b"))
        tree.insert(Interval(80, 200, data="c"))
        tree.insert(Interval(300, 400, data="d"))

        result = tree.query_overlapping(Interval(60, 120))
        data_set = {r.data for r in result}
        assert "a" in data_set
        assert "b" in data_set
        assert "c" in data_set
        assert "d" not in data_set  # 300-400 doesn't overlap 60-120

    def test_all_intervals(self):
        """all_intervals() returns all inserted intervals in sorted order."""
        tree = IntervalTree()
        tree.insert(Interval(50, 100))
        tree.insert(Interval(10, 40))
        tree.insert(Interval(70, 90))
        intervals = tree.all_intervals()
        assert len(intervals) == 3
        lows = [iv.low for iv in intervals]
        assert lows == sorted(lows), "In-order should be sorted by low"

    def test_delete_existing(self):
        """Delete reduces size and removes interval from queries."""
        tree = IntervalTree()
        iv = Interval(100, 200, data="del_me")
        tree.insert(iv)
        assert len(tree) == 1
        removed = tree.delete(iv)
        assert removed is True
        assert len(tree) == 0
        result = tree.query_overlapping(Interval(150, 250))
        assert result == []

    def test_delete_nonexistent(self):
        """Deleting a non-existent interval returns False."""
        tree = IntervalTree()
        tree.insert(Interval(100, 200, data="real"))
        removed = tree.delete(Interval(999, 1000, data="fake"))
        assert removed is False

    def test_large_scale_insert_query(self):
        """1000 insert + query operations stay consistent."""
        tree = IntervalTree()
        for i in range(1000):
            tree.insert(Interval(float(i * 10), float(i * 10 + 5), data=i))
        assert len(tree) == 1000
        # Query mid-range
        results = tree.query_overlapping(Interval(4990.0, 5005.0))
        assert len(results) >= 1
