from time import perf_counter
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.agent import (
    GetTicketArguments,
    GetTicketCommentsArguments,
    UpdateTicketStatusArguments,
)
from app.services.agent_tool_registry import AgentToolRegistry
from app.services.agent_tool_log_service import AgentToolLogService
from app.services.ticket_service import TicketService
from app.services.ticket_comment_service import TicketCommentService


class AgentToolService:

    def __init__(
        self,
        db: Session,
        current_user: User,
        log_db: Session | None = None,
        allowed_tool_names: set[str] | None = None,
        expected_ticket_id: int | None = None,
    ):
        self.db = db
        self.current_user = current_user

        self.ticket_service = TicketService(db)
        self.comment_service = TicketCommentService(db)

        self.log_db = log_db if log_db is not None else db
        self.independent_log_session = (
            log_db is not None and log_db is not db
        )

        self.log_service = AgentToolLogService(self.log_db)

        # None 表示沿用原有角色权限，不额外限制任务工具。
        # set() 表示当前任务不允许使用任何工具。
        self.allowed_tool_names = (
            None
            if allowed_tool_names is None
            else set(allowed_tool_names)
        )

        # 当前任务计划允许访问的工单 ID。
        self.expected_ticket_id = expected_ticket_id

        self.available_tools = {
            definition.name: getattr(self, definition.handler_name)
            for definition in AgentToolRegistry.get_all(
                role=current_user.role
            )
        }

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        """获取当前角色和当前任务允许使用的工具定义。"""

        definitions = AgentToolRegistry.get_openai_tools(
            role=self.current_user.role
        )

        if self.allowed_tool_names is None:
            return definitions

        return [
            item
            for item in definitions
            if item["function"]["name"] in self.allowed_tool_names
        ]

    def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """执行工具，并记录调用结果和耗时。"""

        started_at = perf_counter()

        definition = AgentToolRegistry.get_by_name(tool_name)

        if definition is None:
            response = {
                "success": False,
                "error": "不支持的工具",
            }

        elif self.current_user.role not in definition.allowed_roles:
            response = {
                "success": False,
                "error": "当前用户没有执行此操作的权限",
            }

        elif (
            self.allowed_tool_names is not None
            and tool_name not in self.allowed_tool_names
        ):
            response = {
                "success": False,
                "error": "当前任务不允许调用该工具",
            }

        elif (
            self.expected_ticket_id is not None
            and (
                type(arguments.get("ticket_id")) is not int
                or arguments.get("ticket_id")
                != self.expected_ticket_id
            )
        ):
            response = {
                "success": False,
                "error": "工具参数中的工单 ID 与任务计划不一致",
            }

        else:
            tool = self.available_tools.get(tool_name)

            if tool is None:
                response = {
                    "success": False,
                    "error": "当前用户没有执行此操作的权限",
                }
            else:
                try:
                    response = tool(arguments)

                except ValidationError as exc:
                    response = {
                        "success": False,
                        "error": "工具参数不合法",
                        "details": exc.errors(include_url=False),
                    }

                except LookupError:
                    response = {
                        "success": False,
                        "error": "工单不存在或无权访问",
                    }

                except PermissionError:
                    response = {
                        "success": False,
                        "error": "当前用户没有执行此操作的权限",
                    }

                except ValueError as exc:
                    response = {
                        "success": False,
                        "error": str(exc),
                    }

        duration_ms = int(
            (perf_counter() - started_at) * 1000
        )

        self.log_service.record(
            user_id=self.current_user.id,
            tool_name=tool_name,
            arguments=arguments,
            response=response,
            duration_ms=duration_ms,
            commit=self.independent_log_session,
        )

        return response

    def record_tool_error(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        error_message: str,
    ) -> dict[str, Any]:
        """记录未进入正常工具执行流程的调用错误。"""

        started_at = perf_counter()

        response = {
            "success": False,
            "error": error_message,
        }

        duration_ms = int(
            (perf_counter() - started_at) * 1000
        )

        self.log_service.record(
            user_id=self.current_user.id,
            tool_name=tool_name,
            arguments=arguments,
            response=response,
            duration_ms=duration_ms,
            commit=self.independent_log_session,
        )

        return response

    def get_ticket(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """查询当前用户有权访问的工单。"""

        params = GetTicketArguments.model_validate(arguments)

        ticket = self.ticket_service.get_ticket_by_id(
            params.ticket_id
        )

        if ticket is None:
            raise LookupError("工单不存在")

        self._check_ticket_access(ticket)

        return {
            "success": True,
            "data": {
                "id": ticket.id,
                "title": ticket.title,
                "description": ticket.description,
                "priority": ticket.priority,
                "status": ticket.status,
                "customer_id": ticket.customer_id,
                "assigned_to_id": ticket.assigned_to_id,
                "created_at": ticket.created_at.isoformat(),
                "updated_at": ticket.updated_at.isoformat(),
            },
        }

    def get_ticket_comments(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """查询当前用户有权访问的工单评论。"""

        params = GetTicketCommentsArguments.model_validate(arguments)

        comments = self.comment_service.get_comments(
            ticket_id=params.ticket_id,
            current_user=self.current_user,
        )

        return {
            "success": True,
            "data": [
                {
                    "id": comment.id,
                    "ticket_id": comment.ticket_id,
                    "user_id": comment.user_id,
                    "content": comment.content,
                    "created_at": comment.created_at.isoformat(),
                }
                for comment in comments
            ],
        }

    def update_ticket_status(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """保留状态更新方法，但不向模型注册或开放此工具。"""

        params = UpdateTicketStatusArguments.model_validate(arguments)

        ticket = self.ticket_service.update_ticket_status(
            ticket_id=params.ticket_id,
            new_status=params.status,
            current_user=self.current_user,
        )

        if ticket is None:
            raise LookupError("工单不存在")

        return {
            "success": True,
            "data": {
                "id": ticket.id,
                "status": ticket.status,
            },
        }

    def _check_ticket_access(self, ticket) -> None:
        """检查当前用户是否有权访问工单。"""

        is_admin = self.current_user.role == "admin"

        is_owner = (
            self.current_user.role == "customer"
            and ticket.customer_id == self.current_user.id
        )

        is_assigned_agent = (
            self.current_user.role == "agent"
            and ticket.assigned_to_id == self.current_user.id
        )

        if not (is_admin or is_owner or is_assigned_agent):
            raise LookupError("工单不存在或无权访问")