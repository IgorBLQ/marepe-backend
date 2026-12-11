import pytest

from commit_msg_lint import lint


@pytest.mark.parametrize(
    "message",
    [
        "fix: return 404 when the vendor does not exist",
        "test(auth): cover the signup route",
        "feat!: require login to list nearby vendors",
        "docs: explain the tests\n\nAdds a table to the README.",
        "Merge pull request #3 from IgorBLQ/test/base-suite",
        'Revert "fix: return 404 when the vendor does not exist"',
        "fix: short title\n\n# Please enter the commit message for your changes.",
    ],
)
def test_valid_messages(message):
    assert lint(message) == []


@pytest.mark.parametrize(
    "message, expected_error",
    [
        ("", "empty"),
        ("Corrige o status do vendedor", "must look like"),
        ("fixed: something", 'type "fixed"'),
        ("fix: Return 404 for missing vendors", "lowercase"),
        ("fix: return 404 for missing vendors.", "period"),
        ("fix: corrige a localização", "ASCII"),
        ("fix: " + "a" * 80, "maximum is 72"),
        ("fix: title\nbody without blank line", "blank line"),
        ("fix: title\n\n" + "b" * 101, "line 3"),
    ],
)
def test_invalid_messages(message, expected_error):
    errors = lint(message)

    assert any(expected_error in error for error in errors), errors
