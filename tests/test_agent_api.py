
import httpx
from openai import APIError
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.conversation import Conversation
from app.models.conversation_message import ConversationMessage
from app.services.conversation_service import ConversationService


def get_auth_headers(user):
    """为测试用户生成 JWT 请求头。"""
    token = create_access_token(
        data={"sub": str(user.id)}
    )
    return {
        "Authorization": f"Bearer {token}"
    }


def test_agent_chat_success(client, user_factory, db_session, monkeypatch):
    """登录用户发送消息后，自动创建对话并保存消息。"""
    user = user_factory(role="customer")
    captured = {}

    class FakeLLMService:
        def __init__(self):
            pass

        def chat_with_tools(
            self,
            message,
            tool_executor,
            history=None,
            return_messages=False,
        ):
            captured["message"] = message
            captured["user_id"] = tool_executor.current_user.id
            captured["history"] = history

            answer = "15号工单目前处于处理中。"
            transcript = [
                {"role": "user", "content": message},
                {"role": "assistant", "content": answer},
            ]

            if return_messages:
                return answer, transcript

            return answer

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        FakeLLMService,
    )

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(user),
        json={"message": "帮我查询15号工单"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["reply"] == "15号工单目前处于处理中。"
    assert isinstance(data["conversation_id"], int)

    assert captured["message"] == "帮我查询15号工单"
    assert captured["user_id"] == user.id
    assert captured["history"] == []

    conversation = db_session.get(
        Conversation,
        data["conversation_id"],
    )

    assert conversation is not None
    assert conversation.user_id == user.id

    messages = db_session.scalars(
        select(ConversationMessage)
        .where(
            ConversationMessage.conversation_id
            == data["conversation_id"]
        )
        .order_by(ConversationMessage.id)
    ).all()

    assert len(messages) == 2
    assert messages[0].role == "user"
    assert messages[0].content == "帮我查询15号工单"
    assert messages[1].role == "assistant"
    assert messages[1].content == "15号工单目前处于处理中。"


def test_agent_chat_reuses_conversation_history(
    client,
    user_factory,
    monkeypatch,
):
    """同一对话的后续请求能够读取之前的聊天历史。"""
    user = user_factory(role="customer")
    captured_histories = []

    class FakeLLMService:
        def __init__(self):
            pass

        def chat_with_tools(
            self,
            message,
            tool_executor,
            history=None,
            return_messages=False,
        ):
            captured_histories.append(history or [])

            answer = f"收到：{message}"
            transcript = [
                {"role": "user", "content": message},
                {"role": "assistant", "content": answer},
            ]

            if return_messages:
                return answer, transcript

            return answer

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        FakeLLMService,
    )

    headers = get_auth_headers(user)

    first_response = client.post(
        "/api/v1/agent/chat",
        headers=headers,
        json={"message": "你好"},
    )

    assert first_response.status_code == 200
    conversation_id = first_response.json()["conversation_id"]

    second_response = client.post(
        "/api/v1/agent/chat",
        headers=headers,
        json={
            "message": "我刚才说了什么？",
            "conversation_id": conversation_id,
        },
    )

    assert second_response.status_code == 200
    assert second_response.json()["conversation_id"] == conversation_id

    assert len(captured_histories) == 2
    assert captured_histories[0] == []

    second_history = captured_histories[1]

    assert any(
        item["role"] == "user" and item["content"] == "你好"
        for item in second_history
    )

    assert any(
        item["role"] == "assistant" and item["content"] == "收到：你好"
        for item in second_history
    )


def test_agent_chat_cannot_access_another_users_conversation(
    client,
    user_factory,
    db_session,
    monkeypatch,
):
    """用户不能访问其他用户的对话。"""
    owner = user_factory(role="customer")
    another_user = user_factory(role="customer")

    conversation = ConversationService(
        db_session
    ).create_conversation(
        user_id=owner.id,
        title="属于其他用户的对话",
    )

    class FakeLLMService:
        def __init__(self):
            pass

        def chat_with_tools(self, *args, **kwargs):
            raise AssertionError("不应该调用 AI 服务")

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        FakeLLMService,
    )

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(another_user),
        json={
            "message": "查看其他人的对话",
            "conversation_id": conversation.id,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "对话不存在或无权访问"


def test_agent_chat_without_token(client):
    """未登录用户不能使用 Agent。"""
    response = client.post(
        "/api/v1/agent/chat",
        json={"message": "帮我查询15号工单"},
    )

    assert response.status_code == 401


def test_agent_chat_empty_message(client, user_factory):
    """Agent 不接受空消息。"""
    user = user_factory()

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(user),
        json={"message": ""},
    )

    assert response.status_code == 422


def test_agent_chat_message_too_long(client, user_factory):
    """Agent 不接受超过 4000 字符的消息。"""
    user = user_factory()

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(user),
        json={"message": "a" * 4001},
    )

    assert response.status_code == 422


def test_agent_chat_ai_service_error(
    client,
    user_factory,
    db_session,
    monkeypatch,
):
    """AI 服务异常时返回 502，并回滚新建对话。"""
    user = user_factory(role="customer")

    class FakeLLMService:
        def __init__(self):
            pass

        def chat_with_tools(
            self,
            message,
            tool_executor,
            history=None,
            return_messages=False,
        ):
            raise APIError(
                "Simulated AI service error",
                request=httpx.Request(
                    "POST",
                    "https://api.example.com/chat",
                ),
                body=None,
            )

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        FakeLLMService,
    )

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(user),
        json={"message": "你好"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
    "AI 服务暂时不可用，请稍后重试。"
)

    conversations = db_session.scalars(
        select(Conversation).where(
            Conversation.user_id == user.id
        )
    ).all()

    assert conversations == []
