import httpx
from openai import APITimeoutError

from app.core.security import create_access_token
from app.schemas.agent import AgentIntent


def get_auth_headers(user):
    token = create_access_token(
        data={"sub": str(user.id)}
    )
    return {
        "Authorization": f"Bearer {token}"
    }


class FakeLLMService:
    """模拟 DeepSeek 服务。"""

    def __init__(self):
        self.client = object()

    def classify_intent(self, message, history=None):
        return AgentIntent(
            intent="query_ticket",
            confidence=0.95,
            reply="用户希望查询工单。",
        )

    def chat_with_tools(self, *args, **kwargs):
        raise AssertionError(
            "任务规划失败时，不应该调用对话模型或执行工具。"
        )


def test_planner_failure_fails_closed_without_tool_execution(
    client,
    user_factory,
    monkeypatch,
):
    """Planner 返回错误 JSON 或校验失败时，不执行任何工具。"""

    user = user_factory(role="customer")

    class BrokenPlanner:
        def __init__(self, llm_service):
            pass

        def plan_task(self, message, history=None):
            raise ValueError("模拟 Planner JSON 解析失败")

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        FakeLLMService,
    )
    monkeypatch.setattr(
        "app.api.agent.AgentTaskPlanner",
        BrokenPlanner,
    )

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(user),
        json={"message": "帮我查询工单 15"},
    )

    assert response.status_code == 200
    assert "无法完成任务规划" in response.json()["reply"]


def test_planner_timeout_returns_502(
    client,
    user_factory,
    monkeypatch,
):
    """Planner 请求 DeepSeek 超时时，接口返回 502。"""

    user = user_factory(role="customer")

    class TimeoutPlanner:
        def __init__(self, llm_service):
            pass

        def plan_task(self, message, history=None):
            raise APITimeoutError(
                request=httpx.Request(
                    "POST",
                    "https://api.deepseek.com/chat/completions",
                )
            )

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        FakeLLMService,
    )
    monkeypatch.setattr(
        "app.api.agent.AgentTaskPlanner",
        TimeoutPlanner,
    )

    response = client.post(
        "/api/v1/agent/chat",
        headers=get_auth_headers(user),
        json={"message": "帮我查询工单 15"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI 服务暂时不可用，请稍后重试。"
    )


def test_intent_classification_timeout_returns_502(
    client,
    user_factory,
    monkeypatch,
):
    """意图识别阶段 DeepSeek 超时时，接口返回 502。"""

    user = user_factory(role="customer")

    class TimeoutLLMService:
        def __init__(self):
            self.client = object()

        def classify_intent(self, message, history=None):
            raise APITimeoutError(
                request=httpx.Request(
                    "POST",
                    "https://api.deepseek.com/chat/completions",
                )
            )

    monkeypatch.setattr(
        "app.api.agent.LLMService",
        TimeoutLLMService,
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
