from app.core.security import create_access_token
from app.models.conversation import Conversation
from app.models.conversation_message import ConversationMessage
from app.services.conversation_service import ConversationService


def auth_headers(user):
    token = create_access_token(data={"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


def create_conversation(db_session, user, title="Test conversation"):
    return ConversationService(db_session).create_conversation(
        user_id=user.id,
        title=title,
    )


def test_list_conversations_returns_only_current_users(
    client,
    user_factory,
    db_session,
):
    owner = user_factory()
    another_user = user_factory()

    own = create_conversation(db_session, owner, "Own conversation")
    create_conversation(db_session, another_user, "Private conversation")

    response = client.get(
        "/api/v1/conversations",
        headers=auth_headers(owner),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == own.id
    assert data[0]["title"] == "Own conversation"


def test_list_conversations_supports_pagination(
    client,
    user_factory,
    db_session,
):
    user = user_factory()

    for index in range(3):
        create_conversation(db_session, user, f"Conversation {index}")

    response = client.get(
        "/api/v1/conversations",
        params={"skip": 1, "limit": 1},
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_conversation_details(
    client,
    user_factory,
    db_session,
):
    user = user_factory()
    conversation = create_conversation(db_session, user)

    response = client.get(
        f"/api/v1/conversations/{conversation.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == conversation.id
    assert response.json()["user_id"] == user.id


def test_get_other_users_conversation_returns_404(
    client,
    user_factory,
    db_session,
):
    owner = user_factory()
    another_user = user_factory()
    conversation = create_conversation(db_session, owner)

    response = client.get(
        f"/api/v1/conversations/{conversation.id}",
        headers=auth_headers(another_user),
    )

    assert response.status_code == 404


def test_get_conversation_messages(
    client,
    user_factory,
    db_session,
):
    user = user_factory()
    conversation = create_conversation(db_session, user)

    db_session.add_all([
        ConversationMessage(
            conversation_id=conversation.id,
            role="user",
            content="Hello",
        ),
        ConversationMessage(
            conversation_id=conversation.id,
            role="assistant",
            content="Hi",
        ),
    ])
    db_session.commit()

    response = client.get(
        f"/api/v1/conversations/{conversation.id}/messages",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["role"] == "user"
    assert data[1]["role"] == "assistant"


def test_update_conversation_title(
    client,
    user_factory,
    db_session,
):
    user = user_factory()
    conversation = create_conversation(db_session, user)

    response = client.patch(
        f"/api/v1/conversations/{conversation.id}",
        headers=auth_headers(user),
        json={"title": "Updated title"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"


def test_update_other_users_conversation_returns_404(
    client,
    user_factory,
    db_session,
):
    owner = user_factory()
    another_user = user_factory()
    conversation = create_conversation(db_session, owner)

    response = client.patch(
        f"/api/v1/conversations/{conversation.id}",
        headers=auth_headers(another_user),
        json={"title": "Unauthorized change"},
    )

    assert response.status_code == 404


def test_update_conversation_rejects_empty_title(
    client,
    user_factory,
    db_session,
):
    user = user_factory()
    conversation = create_conversation(db_session, user)

    response = client.patch(
        f"/api/v1/conversations/{conversation.id}",
        headers=auth_headers(user),
        json={"title": "   "},
    )

    assert response.status_code == 422


def test_delete_conversation_and_cascade_messages(
    client,
    user_factory,
    db_session,
):
    user = user_factory()
    conversation = create_conversation(db_session, user)

    message = ConversationMessage(
        conversation_id=conversation.id,
        role="user",
        content="Delete me",
    )
    db_session.add(message)
    db_session.commit()

    conversation_id = conversation.id
    message_id = message.id

    response = client.delete(
        f"/api/v1/conversations/{conversation_id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(Conversation, conversation_id) is None
    assert db_session.get(ConversationMessage, message_id) is None


def test_delete_other_users_conversation_returns_404(
    client,
    user_factory,
    db_session,
):
    owner = user_factory()
    another_user = user_factory()
    conversation = create_conversation(db_session, owner)

    response = client.delete(
        f"/api/v1/conversations/{conversation.id}",
        headers=auth_headers(another_user),
    )

    assert response.status_code == 404
    assert db_session.get(Conversation, conversation.id) is not None


def test_conversation_api_requires_authentication(client):
    response = client.get("/api/v1/conversations")
    assert response.status_code == 401


def test_conversation_list_rejects_invalid_pagination(
    client,
    user_factory,
):
    user = user_factory()

    response = client.get(
        "/api/v1/conversations",
        params={"skip": -1},
        headers=auth_headers(user),
    )

    assert response.status_code == 422
