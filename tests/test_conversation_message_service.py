
import pytest

from app.services.conversation_service import ConversationService
from app.services.conversation_message_service import (
    ConversationMessageService,
)


def create_test_conversation(db_session, user):
    service = ConversationService(db_session)

    return service.create_conversation(
        user_id=user.id,
        title="消息测试对话",
    )


def test_add_user_message(db_session, user_factory):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    message = service.add_message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="user",
        content="你好，帮我查询工单。",
    )

    assert message.id is not None
    assert message.conversation_id == conversation.id
    assert message.role == "user"
    assert message.content == "你好，帮我查询工单。"


def test_add_assistant_message(db_session, user_factory):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    message = service.add_message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="assistant",
        content="你好，我来帮你查询。",
    )

    assert message.role == "assistant"
    assert message.content == "你好，我来帮你查询。"


def test_add_tool_message(db_session, user_factory):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    message = service.add_message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="tool",
        content='{"ticket_id": 2, "status": "open"}',
        tool_call_id="call_test_123",
        name="get_ticket",
    )

    assert message.role == "tool"
    assert message.tool_call_id == "call_test_123"
    assert message.name == "get_ticket"


def test_add_assistant_tool_calls(db_session, user_factory):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    tool_calls = [
        {
            "id": "call_test_123",
            "type": "function",
            "function": {
                "name": "get_ticket",
                "arguments": '{"ticket_id": 2}',
            },
        }
    ]

    message = service.add_message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="assistant",
        tool_calls=tool_calls,
    )

    assert message.role == "assistant"
    assert message.tool_calls == tool_calls


def test_add_message_rejects_invalid_role(db_session, user_factory):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    with pytest.raises(ValueError):
        service.add_message(
            conversation_id=conversation.id,
            user_id=user.id,
            role="system",
            content="不允许保存 system 消息",
        )


def test_tool_message_requires_tool_call_id(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    with pytest.raises(ValueError):
        service.add_message(
            conversation_id=conversation.id,
            user_id=user.id,
            role="tool",
            content="工具执行结果",
        )


def test_message_requires_content_or_tool_calls(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    with pytest.raises(ValueError):
        service.add_message(
            conversation_id=conversation.id,
            user_id=user.id,
            role="user",
        )


def test_user_cannot_add_message_to_other_users_conversation(
    db_session,
    user_factory,
):
    user_a = user_factory(role="customer")
    user_b = user_factory(role="customer")

    conversation = create_test_conversation(db_session, user_a)

    service = ConversationMessageService(db_session)

    with pytest.raises(LookupError):
        service.add_message(
            conversation_id=conversation.id,
            user_id=user_b.id,
            role="user",
            content="尝试访问别人的对话",
        )


def test_get_messages_returns_chronological_order(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    first = service.add_message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="user",
        content="第一条消息",
    )

    second = service.add_message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="assistant",
        content="第二条消息",
    )

    messages = service.get_messages(
        conversation_id=conversation.id,
        user_id=user.id,
    )

    assert len(messages) == 2
    assert messages[0].id == first.id
    assert messages[1].id == second.id


def test_get_recent_messages_returns_limited_history(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    created_messages = []

    for index in range(5):
        message = service.add_message(
            conversation_id=conversation.id,
            user_id=user.id,
            role="user",
            content=f"消息 {index}",
        )
        created_messages.append(message)

    messages = service.get_recent_messages(
        conversation_id=conversation.id,
        user_id=user.id,
        limit=2,
    )

    assert len(messages) == 2
    assert messages[0].id == created_messages[3].id
    assert messages[1].id == created_messages[4].id


def test_get_messages_rejects_other_users(
    db_session,
    user_factory,
):
    user_a = user_factory(role="customer")
    user_b = user_factory(role="customer")

    conversation = create_test_conversation(db_session, user_a)

    service = ConversationMessageService(db_session)

    with pytest.raises(LookupError):
        service.get_messages(
            conversation_id=conversation.id,
            user_id=user_b.id,
        )


def test_get_recent_messages_rejects_invalid_limit(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    conversation = create_test_conversation(db_session, user)

    service = ConversationMessageService(db_session)

    with pytest.raises(ValueError):
        service.get_recent_messages(
            conversation_id=conversation.id,
            user_id=user.id,
            limit=0,
        )
