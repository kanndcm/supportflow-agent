
from app.services.ticket_context_service import (
    extract_ticket_ids,
    resolve_ticket_id,
)


def test_extract_ticket_id_from_chinese_message():
    assert extract_ticket_ids("帮我查询工单 15") == [15]


def test_extract_ticket_id_from_ticket_id_format():
    assert extract_ticket_ids("请查询工单 ID 为 25 的详情") == [25]


def test_extract_multiple_ticket_ids():
    assert extract_ticket_ids("请比较工单 15 和工单 16") == [15, 16]


def test_current_message_has_priority_over_history():
    history = [
        {
            "role": "user",
            "content": "帮我查询工单 15",
        }
    ]

    ticket_id, ambiguous = resolve_ticket_id(
        current_message="现在查询工单 16",
        history=history,
    )

    assert ticket_id == 16
    assert ambiguous is False


def test_resolve_ticket_id_from_previous_user_message():
    history = [
        {
            "role": "user",
            "content": "帮我查询工单 15",
        },
        {
            "role": "assistant",
            "content": "工单 15 当前处于处理中。",
        },
    ]

    ticket_id, ambiguous = resolve_ticket_id(
        current_message="那它的评论呢？",
        history=history,
    )

    assert ticket_id == 15
    assert ambiguous is False


def test_assistant_message_cannot_authorize_ticket_id():
    history = [
        {
            "role": "assistant",
            "content": "你可以查询工单 15。",
        }
    ]

    ticket_id, ambiguous = resolve_ticket_id(
        current_message="查询它的评论",
        history=history,
    )

    assert ticket_id is None
    assert ambiguous is False


def test_multiple_ticket_ids_require_clarification():
    ticket_id, ambiguous = resolve_ticket_id(
        current_message="请查询工单 15 和工单 16",
        history=[],
    )

    assert ticket_id is None
    assert ambiguous is True


def test_latest_user_ticket_id_is_used():
    history = [
        {
            "role": "user",
            "content": "查询工单 15",
        },
        {
            "role": "assistant",
            "content": "工单 15 当前处于处理中。",
        },
        {
            "role": "user",
            "content": "再查询一下工单 16",
        },
        {
            "role": "assistant",
            "content": "工单 16 当前处于待处理状态。",
        },
    ]

    ticket_id, ambiguous = resolve_ticket_id(
        current_message="它的评论呢？",
        history=history,
    )

    assert ticket_id == 16
    assert ambiguous is False


def test_no_ticket_id_returns_none():
    ticket_id, ambiguous = resolve_ticket_id(
        current_message="帮我查询一下工单",
        history=[],
    )

    assert ticket_id is None
    assert ambiguous is False


def test_does_not_reuse_ticket_id_after_unrelated_user_message():
    history = [
        {
            "role": "user",
            "content": "查询工单 15",
        },
        {
            "role": "assistant",
            "content": "工单 15 当前处于处理中。",
        },
        {
            "role": "user",
            "content": "顺便问一下，系统支持哪些功能？",
        },
        {
            "role": "assistant",
            "content": "系统支持工单查询和评论查询。",
        },
    ]

    ticket_id, ambiguous = resolve_ticket_id(
        current_message="那它的评论呢？",
        history=history,
    )

    assert ticket_id is None
    assert ambiguous is False


def test_latest_user_message_with_multiple_ids_requires_clarification():
    history = [
        {
            "role": "user",
            "content": "查询工单 15",
        },
        {
            "role": "assistant",
            "content": "工单 15 当前处于处理中。",
        },
        {
            "role": "user",
            "content": "请比较工单 16 和工单 17",
        },
        {
            "role": "assistant",
            "content": "这两张工单有不同的状态。",
        },
    ]

    ticket_id, ambiguous = resolve_ticket_id(
        current_message="它的评论呢？",
        history=history,
    )

    assert ticket_id is None
    assert ambiguous is True
