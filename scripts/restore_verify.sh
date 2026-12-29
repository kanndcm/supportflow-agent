#!/bin/sh
set -eu

TEMP_DB="$1"
DUMP_FILE="$2"

case "$TEMP_DB" in
    supportflow_restore_verify_*) ;;
    *)
        echo "????????????" >&2
        exit 1
        ;;
esac

if [ ! -s "$DUMP_FILE" ]; then
    echo "??????????" >&2
    exit 1
fi

cleanup() {
    dropdb -U "$POSTGRES_USER" --if-exists "$TEMP_DB" >/dev/null 2>&1 || true
}

trap cleanup EXIT

echo "??????..."
pg_restore --list "$DUMP_FILE" >/dev/null

echo "???????..."
createdb -U "$POSTGRES_USER" "$TEMP_DB"

echo "?????..."
pg_restore \
    --exit-on-error \
    --no-owner \
    --no-privileges \
    -U "$POSTGRES_USER" \
    -d "$TEMP_DB" \
    "$DUMP_FILE"

echo "RESTORE_SUCCEEDED"

echo "MIGRATION_VERSION:"
psql -X -v ON_ERROR_STOP=1 \
    -U "$POSTGRES_USER" \
    -d "$TEMP_DB" \
    -Atc "SELECT version_num FROM alembic_version"

echo "TABLE_ROW_COUNTS:"
psql -X -v ON_ERROR_STOP=1 \
    -U "$POSTGRES_USER" \
    -d "$TEMP_DB" \
    -Atc "
SELECT 'users', count(*) FROM users
UNION ALL SELECT 'tickets', count(*) FROM tickets
UNION ALL SELECT 'ticket_comments', count(*) FROM ticket_comments
UNION ALL SELECT 'conversations', count(*) FROM conversations
UNION ALL SELECT 'conversation_messages', count(*) FROM conversation_messages
UNION ALL SELECT 'knowledge_documents', count(*) FROM knowledge_documents
UNION ALL SELECT 'knowledge_chunks', count(*) FROM knowledge_chunks
UNION ALL SELECT 'agent_tool_logs', count(*) FROM agent_tool_logs
ORDER BY 1;
"

echo "RESTORE_CHECKS_COMPLETED"
