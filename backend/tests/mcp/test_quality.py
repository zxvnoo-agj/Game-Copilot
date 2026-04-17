"""Unit tests for search result quality features.

This module tests relevance scoring, deduplication, and result limiting
functionality.
"""

import pytest

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from mcp.utils import (
    calculate_relevance_score,
    filter_by_relevance,
    sort_by_relevance,
    limit_results,
    deduplicate_results,
)


class TestRelevanceScoring:
    """Test suite for relevance scoring functionality."""

    def test_exact_match_high_score(self):
        """Test that exact match in title gives high score."""
        query = "Elden Ring"
        title = "Elden Ring Complete Guide"

        score = calculate_relevance_score(query, title)

        assert score > 0.7
        assert score <= 1.0

    def test_partial_match_medium_score(self):
        """Test that partial match gives medium score."""
        query = "Elden Ring boss guide"
        title = "Best Weapons in Elden Ring"

        score = calculate_relevance_score(query, title)

        assert score > 0.3
        assert score < 0.9

    def test_no_match_low_score(self):
        """Test that no match gives low score."""
        query = "Cyberpunk 2077"
        title = "Animal Crossing New Horizons Tips"

        score = calculate_relevance_score(query, title)

        assert score < 0.3

    def test_empty_query_returns_zero(self):
        """Test that empty query returns 0."""
        score = calculate_relevance_score("", "Some Title")
        assert score == 0.0

    def test_empty_title_returns_zero(self):
        """Test that empty title returns 0."""
        score = calculate_relevance_score("Some Query", "")
        assert score == 0.0

    def test_score_range_normalized(self):
        """Test that all scores are within 0.0-1.0 range."""
        test_cases = [
            ("原神攻略", "原神新手攻略合集"),
            ("Dark Souls", "Dark Souls Remastered Boss Guide"),
            ("Random Query", "Totally Unrelated Title"),
        ]

        for query, title in test_cases:
            score = calculate_relevance_score(query, title)
            assert 0.0 <= score <= 1.0


class TestRelevanceFiltering:
    """Test suite for relevance filtering functionality."""

    @pytest.fixture
    def sample_results(self):
        """Provide sample results for filtering tests."""
        return [
            {
                "title": "Elden Ring Guide",
                "summary": "Complete walkthrough",
                "relevance_score": 0.95,
            },
            {"title": "Dark Souls Tips", "summary": "Helpful tips", "relevance_score": 0.85},
            {"title": "Random Article", "summary": "Not related", "relevance_score": 0.2},
            {"title": "Another Guide", "summary": "Somewhat related", "relevance_score": 0.5},
        ]

    def test_filter_by_high_threshold(self, sample_results):
        """Test filtering with high threshold."""
        filtered = filter_by_relevance(sample_results, "Elden Ring", min_threshold=0.8)

        assert len(filtered) == 2
        assert all(r["relevance_score"] >= 0.8 for r in filtered)

    def test_filter_by_low_threshold(self, sample_results):
        """Test filtering with low threshold."""
        filtered = filter_by_relevance(sample_results, "game", min_threshold=0.3)

        assert len(filtered) >= 2
        assert all(r["relevance_score"] >= 0.3 for r in filtered)

    def test_filter_empty_list(self):
        """Test filtering empty list."""
        filtered = filter_by_relevance([], "query")
        assert filtered == []


class TestResultSorting:
    """Test suite for result sorting functionality."""

    @pytest.fixture
    def unsorted_results(self):
        """Provide unsorted results."""
        return [
            {"title": "C", "relevance_score": 0.5},
            {"title": "A", "relevance_score": 0.9},
            {"title": "B", "relevance_score": 0.7},
        ]

    def test_sort_by_relevance_descending(self, unsorted_results):
        """Test sorting by relevance in descending order."""
        sorted_results = sort_by_relevance(unsorted_results)

        scores = [r["relevance_score"] for r in sorted_results]
        assert scores == [0.9, 0.7, 0.5]

    def test_sort_empty_list(self):
        """Test sorting empty list."""
        sorted_results = sort_by_relevance([])
        assert sorted_results == []

    def test_sort_missing_score_defaults_to_zero(self):
        """Test that missing relevance_score defaults to 0."""
        results = [
            {"title": "A"},
            {"title": "B", "relevance_score": 0.5},
        ]

        sorted_results = sort_by_relevance(results)

        assert sorted_results[0]["title"] == "B"
        assert sorted_results[1]["title"] == "A"


class TestResultLimiting:
    """Test suite for result limiting functionality."""

    @pytest.fixture
    def many_results(self):
        """Provide many results."""
        return [{"title": f"Result {i}"} for i in range(10)]

    def test_limit_results(self, many_results):
        """Test limiting results to max_results."""
        limited = limit_results(many_results, max_results=3)

        assert len(limited) == 3

    def test_limit_more_than_available(self, many_results):
        """Test limiting when max_results > available."""
        limited = limit_results(many_results, max_results=20)

        assert len(limited) == 10

    def test_limit_empty_list(self):
        """Test limiting empty list."""
        limited = limit_results([])
        assert limited == []


class TestDeduplication:
    """Test suite for result deduplication functionality."""

    @pytest.fixture
    def duplicate_results(self):
        """Provide results with duplicates."""
        return [
            {"title": "Guide A", "url": "https://example.com/1", "relevance_score": 0.9},
            {"title": "Guide B", "url": "https://example.com/2", "relevance_score": 0.8},
            {"title": "Guide A Duplicate", "url": "https://example.com/1", "relevance_score": 0.7},
            {"title": "Guide C", "url": "https://example.com/3", "relevance_score": 0.6},
        ]

    def test_deduplicate_by_url(self, duplicate_results):
        """Test deduplication by URL."""
        deduplicated = deduplicate_results(duplicate_results)

        assert len(deduplicated) == 3

        # Check that higher relevance score is kept
        urls = [r["url"] for r in deduplicated]
        assert "https://example.com/1" in urls

    def test_keep_higher_relevance_score(self, duplicate_results):
        """Test that higher relevance score is kept for duplicates."""
        deduplicated = deduplicate_results(duplicate_results)

        # Find the result for URL 1
        result_1 = next(r for r in deduplicated if r["url"] == "https://example.com/1")
        assert result_1["relevance_score"] == 0.9

    def test_deduplicate_empty_list(self):
        """Test deduplication of empty list."""
        deduplicated = deduplicate_results([])
        assert deduplicated == []

    def test_no_duplicates_unchanged(self):
        """Test that list without duplicates remains unchanged."""
        results = [
            {"title": "A", "url": "https://a.com", "relevance_score": 0.9},
            {"title": "B", "url": "https://b.com", "relevance_score": 0.8},
        ]

        deduplicated = deduplicate_results(results)

        assert len(deduplicated) == 2


class TestQualityValidation:
    """Test suite for overall quality validation."""

    def test_relevance_rate_calculation(self):
        """Test calculation of relevance rate (SC-002)."""
        query = "Elden Ring"
        results = [
            {"title": "Elden Ring Guide", "summary": "Complete walkthrough"},
            {"title": "Elden Ring Bosses", "summary": "All bosses"},
            {"title": "Dark Souls 3 Tips", "summary": "Not related to query"},
            {"title": "Elden Ring Weapons", "summary": "Best weapons"},
        ]

        # Calculate relevance scores
        scored_results = filter_by_relevance(results, query, min_threshold=0.3)

        # At least 90% should be relevant
        relevant_count = len(scored_results)
        total_count = len(results)
        relevance_rate = relevant_count / total_count

        assert relevance_rate >= 0.9, f"Relevance rate {relevance_rate} is below 90%"
