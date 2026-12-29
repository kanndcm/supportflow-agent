from dataclasses import dataclass
from typing import Any

from app.schemas.agent import (
    GetTicketArguments,
    GetTicketCommentsArguments,
)


@dataclass(frozen=True)
class ToolDefinition:
    """单个 Agent 工具的定义。"""

    name: str
    description: str
    parameters: dict[str, Any]
    handler_name: str
    allowed_roles: frozenset[str] = frozenset()


class AgentToolRegistry:
    """Agent 工具注册中心。"""

    _definitions: dict[str, ToolDefinition] = {}

    VALID_ROLES = frozenset({"admin", "agent", "customer"})

    @classmethod
    def register(cls, definition: ToolDefinition) -> None:
        """注册工具，并验证工具定义。"""

        if not isinstance(definition, ToolDefinition):
            raise TypeError("definition must be a ToolDefinition instance")

        if not definition.name or not definition.name.strip():
            raise ValueError("Tool name cannot be empty")

        if not definition.handler_name:
            raise ValueError("Tool handler_name cannot be empty")

        if definition.name in cls._definitions:
            raise ValueError(f"Tool already registered: {definition.name}")

        if not isinstance(definition.allowed_roles, frozenset):
            raise TypeError("allowed_roles must be a frozenset")

        invalid_roles = definition.allowed_roles - cls.VALID_ROLES
        if invalid_roles:
            raise ValueError(f"Invalid tool roles: {sorted(invalid_roles)}")

        cls._definitions[definition.name] = definition

    @classmethod
    def get_all(
        cls,
        role: str | None = None,
    ) -> tuple[ToolDefinition, ...]:
        """获取全部工具，或获取指定角色允许使用的工具。"""

        definitions = tuple(cls._definitions.values())

        if role is None:
            return definitions

        return tuple(
            definition
            for definition in definitions
            if role in definition.allowed_roles
        )

    @classmethod
    def get_by_name(cls, name: str) -> ToolDefinition | None:
        """根据名称查找工具。"""

        return cls._definitions.get(name)

    @classmethod
    def get_openai_tools(
        cls,
        role: str | None = None,
    ) -> list[dict[str, Any]]:
        """生成 DeepSeek/OpenAI 兼容的工具定义。"""

        return [
            {
                "type": "function",
                "function": {
                    "name": definition.name,
                    "description": definition.description,
                    "parameters": definition.parameters,
                },
            }
            for definition in cls.get_all(role=role)
        ]

    @classmethod
    def unregister(cls, name: str) -> bool:
        """注销工具。"""

        return cls._definitions.pop(name, None) is not None


# 默认只读工具允许三种角色使用。
# 工单数据访问权限仍由 AgentToolService 进一步检查。
READ_ONLY_ROLES = frozenset({"admin", "agent", "customer"})


AgentToolRegistry.register(
    ToolDefinition(
        name="get_ticket",
        description=(
            "查询指定工单的详细信息。"
            "当用户询问工单状态、标题、描述或处理进度时使用。"
        ),
        parameters=GetTicketArguments.model_json_schema(),
        handler_name="get_ticket",
        allowed_roles=READ_ONLY_ROLES,
    )
)

AgentToolRegistry.register(
    ToolDefinition(
        name="get_ticket_comments",
        description=(
            "查询指定工单的全部评论和沟通记录。"
            "当用户询问工单评论、客服回复或沟通历史时使用。"
        ),
        parameters=GetTicketCommentsArguments.model_json_schema(),
        handler_name="get_ticket_comments",
        allowed_roles=READ_ONLY_ROLES,
    )
)