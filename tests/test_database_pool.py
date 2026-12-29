from app.core.config import settings
from app.db.database import engine


def test_database_pool_size():
    assert engine.pool.size() == settings.DB_POOL_SIZE


def test_database_pool_max_overflow():
    assert engine.pool._max_overflow == settings.DB_MAX_OVERFLOW


def test_database_pool_timeout():
    assert engine.pool._timeout == settings.DB_POOL_TIMEOUT_SECONDS


def test_database_pool_recycle():
    assert engine.pool._recycle == settings.DB_POOL_RECYCLE_SECONDS


def test_database_pool_pre_ping_enabled():
    assert engine.pool._pre_ping is True
