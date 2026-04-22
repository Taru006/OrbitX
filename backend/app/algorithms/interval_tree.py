"""
Interval Tree — Custom Augmented BST Implementation
=====================================================
Stores collision time intervals and supports efficient overlap queries.

Data Structure:
---------------
An augmented Binary Search Tree (BST) where:
  - Each node stores an interval [low, high]
  - Each node also stores `max_high`: the maximum `high` value in its subtree
  - The BST is keyed on `low` (interval start time)

This augmentation allows pruning of subtrees during overlap queries:
  if node.left.max_high < query.low → no overlap possible in left subtree

Operations:
  - insert(interval):          O(log n) amortized (BST insert + propagate max)
  - query_overlapping(interval): O(log n + k) where k = number of results
  - delete(interval):          O(log n)
  - all_intervals():           O(n) in-order traversal

Overlap Condition:
  [a, b] overlaps [c, d]  iff  a ≤ d AND c ≤ b

Space Complexity: O(n) nodes
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Any


@dataclass
class Interval:
    """A time interval [low, high] with associated data."""
    low: float              # Start time (seconds)
    high: float             # End time (seconds)
    data: Any = None        # Associated CollisionEvent or ManoeuvreSlot


@dataclass
class _Node:
    """Internal BST node (not exposed to users)."""
    interval: Interval
    max_high: float         # Max `high` in this subtree (augmentation key)
    left: Optional[_Node] = field(default=None, repr=False)
    right: Optional[_Node] = field(default=None, repr=False)


def _max_high(node: Optional[_Node]) -> float:
    """Safe max_high accessor for None nodes."""
    return node.max_high if node is not None else float('-inf')


class IntervalTree:
    """
    Augmented BST-based interval tree for O(log n) insertion and overlap queries.

    Example:
        tree = IntervalTree()
        tree.insert(Interval(low=100.0, high=500.0, data="event_1"))
        overlaps = tree.query_overlapping(Interval(low=300.0, high=600.0))
    """

    def __init__(self):
        self._root: Optional[_Node] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    # ─── Public API ────────────────────────────────────────────────────────────

    def insert(self, interval: Interval) -> None:
        """
        Insert an interval into the tree (iterative, avoids recursion limit).
        Time Complexity: O(n) worst case for unbalanced tree; O(log n) average.
        Space Complexity: O(h) stack for augmentation path
        """
        new_node = _Node(interval=interval, max_high=interval.high)
        if self._root is None:
            self._root = new_node
            self._size += 1
            return

        # Walk down from root, keeping track of path for augmentation update
        path: List[_Node] = []
        node = self._root
        while True:
            path.append(node)
            if interval.low <= node.interval.low:
                if node.left is None:
                    node.left = new_node
                    break
                node = node.left
            else:
                if node.right is None:
                    node.right = new_node
                    break
                node = node.right

        # Propagate max_high up the path
        for ancestor in reversed(path):
            ancestor.max_high = max(
                ancestor.interval.high,
                _max_high(ancestor.left),
                _max_high(ancestor.right),
            )

        self._size += 1

    def query_overlapping(self, query: Interval) -> List[Interval]:
        """
        Return all intervals that overlap with `query` (iterative stack traversal).

        Overlap condition: query.low ≤ node.high AND node.low ≤ query.high

        Pruning rule: if subtree max_high < query.low → skip entire subtree
                      if node.low > query.high → skip right subtree

        Time Complexity: O(log n + k) where k = number of overlapping results
        """
        results: List[Interval] = []
        if self._root is None:
            return results

        stack: List[_Node] = [self._root]
        while stack:
            node = stack.pop()

            # Pruning: if max_high of this subtree < query.low, skip
            if node.max_high < query.low:
                continue

            # Check current node overlap
            if node.interval.low <= query.high and query.low <= node.interval.high:
                results.append(node.interval)

            # Push left child (if exists and might overlap)
            if node.left is not None and node.left.max_high >= query.low:
                stack.append(node.left)

            # Push right child (if node.low ≤ query.high)
            if node.right is not None and node.interval.low <= query.high:
                stack.append(node.right)

        return results

    def delete(self, interval: Interval) -> bool:
        """
        Delete an interval (matched by low, high, and data identity).
        Time Complexity: O(log n)
        Returns True if removed, False if not found.
        """
        self._root, removed = self._delete(self._root, interval)
        if removed:
            self._size -= 1
        return removed

    def all_intervals(self) -> List[Interval]:
        """
        Return all intervals via iterative in-order traversal.
        Time Complexity: O(n)
        """
        result: List[Interval] = []
        stack: List[_Node] = []
        node = self._root
        while node is not None or stack:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            result.append(node.interval)
            node = node.right
        return result

    # ─── Internal Helper Methods ──────────────────────────────────────────────

    def _delete(
        self,
        node: Optional[_Node],
        target: Interval,
    ) -> tuple[Optional[_Node], bool]:
        """BST delete with augmentation repair."""
        if node is None:
            return None, False

        removed = False
        if target.low < node.interval.low:
            node.left, removed = self._delete(node.left, target)
        elif target.low > node.interval.low:
            node.right, removed = self._delete(node.right, target)
        else:
            # Matching low — check high and data
            if node.interval.high == target.high and node.interval.data == target.data:
                removed = True
                if node.left is None:
                    return node.right, True
                if node.right is None:
                    return node.left, True
                # Two children: replace with in-order successor
                successor = self._min_node(node.right)
                node.interval = successor.interval
                node.right, _ = self._delete(node.right, successor.interval)
            else:
                # Same low, different interval — try right subtree
                node.right, removed = self._delete(node.right, target)

        if not removed and node is not None:
            pass  # Not our target

        if node is not None:
            node.max_high = max(
                node.interval.high,
                _max_high(node.left),
                _max_high(node.right),
            )
        return node, removed

    def _min_node(self, node: _Node) -> _Node:
        """Find the leftmost (minimum key) node in subtree."""
        while node.left is not None:
            node = node.left
        return node

    def _inorder(self, node: Optional[_Node], result: List[Interval]) -> None:
        """In-order traversal collecting all intervals."""
        if node is None:
            return
        self._inorder(node.left, result)
        result.append(node.interval)
        self._inorder(node.right, result)
