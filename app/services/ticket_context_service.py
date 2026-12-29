
import re
from typing import Any


TICKET_ID_PATTERN = re.compile(
    r"(?:工单|ticket)\s*"
    r"(?:(?:编号|号码|id|号)\s*)?"
    r"(?:为|是|[:：#\-])?\s*"
    r"(\d+)",
    re.IGNORECASE,
)


def extract_ticket_ids(message: str) -> list[int]:
    """从一条消息中提取明确提及的工单编号。"""

    if not message:
        return []

    ticket_ids: list[int] = []

    for match in TICKET_ID_PATTERN.finditer(message):
        ticket_id = int(match.group(1))

        if ticket_id > 0 and ticket_id not in ticket_ids:
            ticket_ids.append(ticket_id)

    return ticket_ids


def resolve_ticket_id(
    current_message: str,
    history: list[dict[str, Any]] | None = None,
) -> tuple[int | None, bool]:
    """
    从当前消息或最近一条用户历史消息中解析工单编号。

    返回：
    - (ticket_id, False)：找到唯一明确编号
    - (None, False)：没有找到明确编号
    - (None, True)：发现多个编号，存在歧义

    安全规则：
    1. 当前消息明确编号优先。
    2. 当前消息没有编号时，只检查最近一条用户消息。
    3. 最近一条用户消息没有编号，不继续向更早历史回溯。
    4. 不使用 assistant 或 tool 消息中的编号作为授权依据。
    """

    current_ids = extract_ticket_ids(current_message)

    if len(current_ids) > 1:
        return None, True

    if len(current_ids) == 1:
        return current_ids[0], False

    if not history:
        return None, False

    # 只保留最近 8 条 user/assistant 消息。
    relevant_history = [
        item
        for item in history
        if item.get("role") in {"user", "assistant"}
        and item.get("content")
    ][-8:]

    # 只检查最近一条用户消息，不再向更早历史回溯。
    latest_user_message = next(
        (
            item["content"]
            for item in reversed(relevant_history)
            if item.get("role") == "user"
        ),
        None,
    )

    if not latest_user_message:
        return None, False

    ticket_ids = extract_ticket_ids(latest_user_message)

    if len(ticket_ids) > 1:
        return None, True

    if len(ticket_ids) == 1:
        return ticket_ids[0], False

    return None, False
