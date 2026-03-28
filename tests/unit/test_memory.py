"""Unit tests for short-term and long-term memory."""

import pytest

from agency.memory.short_term import ConversationHistory


# ── ConversationHistory ───────────────────────────────────────────────────────

def test_add_user_message():
    history = ConversationHistory()
    history.add_user("Hello")
    assert len(history) == 1
    assert history.messages[0]["role"] == "user"
    assert history.messages[0]["content"] == "Hello"


def test_add_assistant_message():
    history = ConversationHistory()
    history.add_user("Hello")
    history.add_assistant("Hi there!")
    assert len(history) == 2
    assert history.messages[1]["role"] == "assistant"


def test_add_tool_results():
    history = ConversationHistory()
    history.add_user("What is 2+2?")
    tool_results = [{"type": "tool_result", "tool_use_id": "id1", "content": "4"}]
    history.add_tool_results(tool_results)
    assert len(history) == 2
    assert history.messages[1]["role"] == "user"


def test_messages_returns_copy():
    """Modifying the returned list must not affect the internal state."""
    history = ConversationHistory()
    history.add_user("Hello")
    msgs = history.messages
    msgs.clear()
    assert len(history) == 1


def test_clear():
    history = ConversationHistory()
    history.add_user("Hello")
    history.add_assistant("Hi")
    history.clear()
    assert len(history) == 0


def test_repr():
    history = ConversationHistory()
    history.add_user("Hello")
    assert "turns=1" in repr(history)
