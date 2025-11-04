"""Tests for the case knowledge base system."""

import asyncio
import tempfile
import shutil
from pathlib import Path
import pytest

from ..case import ProblemCase, FileCaseProvider


class TestProblemCase:
    """Test the ProblemCase dataclass."""

    def test_case_creation(self):
        """Test creating a problem case."""
        case = ProblemCase(
            id="test-1",
            problem_description="Test problem",
            solution="Test solution",
            tags=["test", "example"]
        )

        assert case.id == "test-1"
        assert case.problem_description == "Test problem"
        assert case.solution == "Test solution"
        assert case.tags == ["test", "example"]
        assert case.similarity_score == 0.0

    def test_case_to_dict(self):
        """Test converting case to dictionary."""
        case = ProblemCase(
            id="test-1",
            problem_description="Test problem",
            solution="Test solution",
            tags=["test"]
        )

        data = case.to_dict()
        assert data["id"] == "test-1"
        assert data["problem_description"] == "Test problem"
        assert data["solution"] == "Test solution"
        assert data["tags"] == ["test"]
        assert "created_at" in data
        assert "updated_at" in data

    def test_case_from_dict(self):
        """Test creating case from dictionary."""
        data = {
            "id": "test-1",
            "problem_description": "Test problem",
            "solution": "Test solution",
            "tags": ["test"],
            "context": {},
            "created_at": "2023-01-01T00:00:00",
            "updated_at": "2023-01-01T00:00:00",
            "similarity_score": 0.5
        }

        case = ProblemCase.from_dict(data)
        assert case.id == "test-1"
        assert case.problem_description == "Test problem"
        assert case.solution == "Test solution"
        assert case.tags == ["test"]
        assert case.similarity_score == 0.5


class TestFileCaseProvider:
    """Test the FileCaseProvider implementation."""

    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_path = tempfile.mkdtemp()
        yield temp_path
        shutil.rmtree(temp_path)

    @pytest.fixture
    def provider(self, temp_dir):
        """Create a FileCaseProvider for testing."""
        return FileCaseProvider(storage_path=temp_dir)

    @pytest.mark.asyncio
    async def test_store_and_get_case(self, provider):
        """Test storing and retrieving a case."""
        case = ProblemCase(
            id="test-1",
            problem_description="How to fix a bug?",
            solution="Use debugging tools",
            tags=["debugging", "bug"]
        )

        # Store case
        success = await provider.store_case(case)
        assert success

        # Retrieve case
        retrieved = await provider.get_case("test-1")
        assert retrieved is not None
        assert retrieved.id == "test-1"
        assert retrieved.problem_description == "How to fix a bug?"
        assert retrieved.solution == "Use debugging tools"
        assert retrieved.tags == ["debugging", "bug"]

    @pytest.mark.asyncio
    async def test_search_cases(self, provider):
        """Test searching for cases."""
        # Store test cases
        cases = [
            ProblemCase(
                id="case-1",
                problem_description="Python import error",
                solution="Check sys.path",
                tags=["python", "import"]
            ),
            ProblemCase(
                id="case-2",
                problem_description="JavaScript async issue",
                solution="Use await properly",
                tags=["javascript", "async"]
            ),
            ProblemCase(
                id="case-3",
                problem_description="Python debugging tips",
                solution="Use pdb module",
                tags=["python", "debugging"]
            )
        ]

        for case in cases:
            await provider.store_case(case)

        # Search by query
        results = await provider.search_cases("Python")
        assert len(results) == 2
        assert all("Python" in case.problem_description for case in results)

        # Search by tags
        results = await provider.search_cases("", tags=["python"])
        assert len(results) == 2

        # Search by query and tags
        results = await provider.search_cases("debugging", tags=["python"])
        assert len(results) == 1
        assert results[0].id == "case-3"

    @pytest.mark.asyncio
    async def test_update_case(self, provider):
        """Test updating a case."""
        case = ProblemCase(
            id="test-1",
            problem_description="Original problem",
            solution="Original solution",
            tags=["original"]
        )

        await provider.store_case(case)

        # Update case
        updates = {
            "solution": "Updated solution",
            "tags": ["original", "updated"]
        }

        success = await provider.update_case("test-1", updates)
        assert success

        # Verify update
        retrieved = await provider.get_case("test-1")
        assert retrieved.solution == "Updated solution"
        assert retrieved.tags == ["original", "updated"]

    @pytest.mark.asyncio
    async def test_delete_case(self, provider):
        """Test deleting a case."""
        case = ProblemCase(
            id="test-1",
            problem_description="Test problem",
            solution="Test solution"
        )

        await provider.store_case(case)

        # Delete case
        success = await provider.delete_case("test-1")
        assert success

        # Verify deletion
        retrieved = await provider.get_case("test-1")
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_list_cases(self, provider):
        """Test listing cases."""
        cases = [
            ProblemCase(
                id="case-1",
                problem_description="Problem 1",
                solution="Solution 1",
                tags=["tag1"]
            ),
            ProblemCase(
                id="case-2",
                problem_description="Problem 2",
                solution="Solution 2",
                tags=["tag2"]
            )
        ]

        for case in cases:
            await provider.store_case(case)

        # List all cases
        results = await provider.list_cases()
        assert len(results) == 2

        # List cases by tags
        results = await provider.list_cases(tags=["tag1"])
        assert len(results) == 1
        assert results[0].id == "case-1"