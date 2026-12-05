
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker

from config import settings


database_url = URL.create(
    drivername="mysql+pymysql",
    username=settings.MYSQL_USER,
    password=settings.MYSQL_PASSWORD,
    host=settings.MYSQL_HOST,
    port=settings.MYSQL_PORT,
    database=settings.MYSQL_DATABASE,
    query={"charset": "utf8mb4"},
)

connect_args = {}

if settings.MYSQL_SSL_CA:
    ca_path = Path(settings.MYSQL_SSL_CA)

    if not ca_path.is_absolute():
        ca_path = Path(__file__).resolve().parents[1] / ca_path

    if not ca_path.is_file():
        raise FileNotFoundError(
            f"TiDB CA certificate not found: {ca_path}"
        )

    connect_args = {
        "ssl_ca": str(ca_path),
        "ssl_verify_cert": True,
        "ssl_verify_identity": True,
    }

engine = create_engine(
    database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=5,
    max_overflow=5,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_mysql_connection():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT VERSION()"))
        return result.scalar()
