
import pytest

from app.services.conversation_service import ConversationService


def test_create_conversation(db_session, user_factory):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user.id,
        title="测试对话",
    )

    assert conversation.id is not None
    assert conversation.user_id == user.id
    assert conversation.title == "测试对话"


def test_create_conversation_with_default_title(db_session, user_factory):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user.id,
    )

    assert conversation.title == "新对话"


def test_create_conversation_with_empty_title(db_session, user_factory):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user.id,
        title="   ",
    )

    assert conversation.title == "新对话"


def test_get_own_conversation(db_session, user_factory):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    created = service.create_conversation(
        user_id=user.id,
        title="我的对话",
    )

    conversation = service.get_conversation(
        conversation_id=created.id,
        user_id=user.id,
    )

    assert conversation.id == created.id
    assert conversation.user_id == user.id


def test_user_cannot_get_other_users_conversation(
    db_session,
    user_factory,
):
    user_a = user_factory(role="customer")
    user_b = user_factory(role="customer")

    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user_a.id,
        title="用户 A 的对话",
    )

    with pytest.raises(LookupError):
        service.get_conversation(
            conversation_id=conversation.id,
            user_id=user_b.id,
        )


def test_get_nonexistent_conversation(db_session, user_factory):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    with pytest.raises(LookupError):
        service.get_conversation(
            conversation_id=999999,
            user_id=user.id,
        )


def test_list_conversations_only_returns_own_conversations(
    db_session,
    user_factory,
):
    user_a = user_factory(role="customer")
    user_b = user_factory(role="customer")

    service = ConversationService(db_session)

    service.create_conversation(user_id=user_a.id, title="A 的对话 1")
    service.create_conversation(user_id=user_a.id, title="A 的对话 2")
    service.create_conversation(user_id=user_b.id, title="B 的对话")

    conversations = service.list_conversations(user_id=user_a.id)

    assert len(conversations) == 2
    assert all(item.user_id == user_a.id for item in conversations)


def test_list_conversations_supports_pagination(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    for index in range(3):
        service.create_conversation(
            user_id=user.id,
            title=f"对话 {index}",
        )

    conversations = service.list_conversations(
        user_id=user.id,
        skip=1,
        limit=1,
    )

    assert len(conversations) == 1


def test_list_conversations_rejects_invalid_limit(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    with pytest.raises(ValueError):
        service.list_conversations(
            user_id=user.id,
            limit=101,
        )


def test_update_conversation_title(db_session, user_factory):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user.id,
        title="旧标题",
    )

    updated = service.update_title(
        conversation_id=conversation.id,
        user_id=user.id,
        title="新标题",
    )

    assert updated.title == "新标题"


def test_update_other_users_conversation_title(
    db_session,
    user_factory,
):
    user_a = user_factory(role="customer")
    user_b = user_factory(role="customer")

    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user_a.id,
        title="用户 A 的对话",
    )

    with pytest.raises(LookupError):
        service.update_title(
            conversation_id=conversation.id,
            user_id=user_b.id,
            title="非法修改",
        )


def test_update_conversation_title_rejects_empty_title(
    db_session,
    user_factory,
):
    user = user_factory(role="customer")
    service = ConversationService(db_session)

    conversation = service.create_conversation(
        user_id=user.id,
        title="原始标题",
    )

    with pytest.raises(ValueError):
        service.update_title(
            conversation_id=conversation.id,
            user_id=user.id,
            title="   ",
        )
