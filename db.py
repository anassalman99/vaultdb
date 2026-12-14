import psycopg2
import psycopg2.extras
from psycopg2 import pool

from config import config

_pool = None


def init_pool():
    global _pool
    if _pool is None:
        _pool = psycopg2.pool.SimpleConnectionPool(1, 10, dsn=config.DATABASE_URL)
    return _pool


def get_conn():
    return init_pool().getconn()


def put_conn(conn):
    init_pool().putconn(conn)


class cursor:
    """Context manager: `with db.cursor() as cur:` gives a dict-cursor and
    commits/rolls back automatically."""

    def __enter__(self):
        self.conn = get_conn()
        self.cur = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        return self.cur

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is None:
                self.conn.commit()
            else:
                self.conn.rollback()
        finally:
            self.cur.close()
            put_conn(self.conn)
