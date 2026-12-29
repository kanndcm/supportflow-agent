from app.core.security import create_access_token
from app.schemas.agent import AgentIntent


def get_auth_headers(user):
    token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "Authorization": f"Bearer {token}"
    }


def test_agent_chat_integrates_intent_classification(
    client,
    user_factory,
    monkeypatch,
):
    user = user_factory(role="customer")
    captured = {}

    class FakeLLMService:

        def __init__(self):
            pass

        def classify_intent(self, message, history=None):
            captured["classified_message"] = message
            captured["classification_history"] = history

            return AgentIntent(
                intent="query_ticket",
                confidence=0.96,
                reply="用户希望查询工单。",
            )

        def chat_with_tools(
            self,
            message,
            tool_executor,
            history=None,
            return_messages=False,
            task_context=None,
        ):
            captured["chat_message"] = message
            captured["task_context"] = task_context
            captured["history"] = history

            answer = "已进入工单查询处理流程。"

            transcript = [
                {
                    "role": "user",
                    "content": message,
                },
                {
                    "role": "assistant",
                    "content": answer,
                },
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
        json={
            "message": "帮我查询工单 15"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["reply"] == "已进入工单查询处理流程。"
    assert isinstance(data["conversation_id"], int)

    assert captured["classified_message"] == "帮我查询工单 15"
    assert captured["chat_message"] == "帮我查询工单 15"

    assert captured["task_context"].intent == "query_ticket"
    assert captured["task_context"].confidence == 0.96


def test_agent_chat_falls_back_when_intent_classification_fails(
    client,
    user_factory,
    monkeypatch,
):
    user = user_factory(role="customer")
    captured = {}

    class FakeLLMService:

        def __init__(self):
            pass

        def classify_intent(self, message, history=None):
            raise ValueError("模拟意图识别结果格式错误")

        def chat_with_tools(
            self,
            message,
            tool_executor,
            history=None,
            return_messages=False,
            task_context=None,
        ):
            captured["task_context"] = task_context

            answer = "正常处理用户消息。"

            transcript = [
                {
                    "role": "user",
                    "content": message,
                },
                {
                    "role": "assistant",
                    "content": answer,
                },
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
        json={
            "message": "你好"
        },
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "正常处理用户消息。"

    assert captured["task_context"].intent == "other"
    assert captured["task_context"].confidence == 0.0