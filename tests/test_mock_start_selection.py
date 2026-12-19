"""Regression guard for the database-backed mock-start question selection path.

The production handler is intentionally inspected through the AST so the test
does not import bot.py or initialize Telegram/database services.
"""
import ast
import unittest
from pathlib import Path


BOT_SOURCE = Path(__file__).resolve().parents[1] / "bot.py"


def find_mock_start_block(tree):
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if not isinstance(test, ast.Compare) or len(test.comparators) != 1:
            continue
        left = test.left
        right = test.comparators[0]
        if (
            isinstance(left, ast.Name)
            and left.id == "path"
            and isinstance(right, ast.Constant)
            and right.value == "/api/mock/start"
        ):
            return node
    raise AssertionError("Could not locate the /api/mock/start handler")


class MockStartQuestionSelectionTests(unittest.TestCase):
    def test_database_and_static_test_paths_reach_question_selection(self):
        tree = ast.parse(BOT_SOURCE.read_text(encoding="utf-8"))
        start_block = find_mock_start_block(tree)

        row_guard = next(
            (
                node for node in ast.walk(start_block)
                if isinstance(node, ast.If)
                and isinstance(node.test, ast.Name)
                and node.test.id == "row"
            ),
            None,
        )
        self.assertIsNotNone(row_guard, "The database row lookup guard is missing")

        parents = {}
        for parent in ast.walk(start_block):
            for child in ast.iter_child_nodes(parent):
                parents[child] = parent

        selected_assignments = [
            node for node in ast.walk(start_block)
            if isinstance(node, (ast.Assign, ast.AnnAssign))
            and (
                any(
                    isinstance(target, ast.Name) and target.id == "selected"
                    for target in node.targets
                )
                if isinstance(node, ast.Assign)
                else isinstance(node.target, ast.Name) and node.target.id == "selected"
            )
        ]
        self.assertGreaterEqual(
            len(selected_assignments),
            2,
            "Both shuffled and unshuffled question-selection branches must assign selected",
        )

        for assignment in selected_assignments:
            ancestor = parents.get(assignment)
            while ancestor is not None:
                self.assertIsNot(
                    ancestor,
                    row_guard,
                    "Question selection must run after both database-row and static-PYQ branches",
                )
                ancestor = parents.get(ancestor)

        safe_response = [
            node for node in ast.walk(start_block)
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "safe_questions"
                for target in node.targets
            )
        ]
        self.assertTrue(
            safe_response,
            "The response question list must be built after selection",
        )


if __name__ == "__main__":
    unittest.main()
