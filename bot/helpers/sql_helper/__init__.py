import logging

from sqlalchemy import BigInteger, Column, LargeBinary, String, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker

from bot import DATABASE_URL

LOGGER = logging.getLogger(__name__)

# Create BASE first
BASE = declarative_base()


# Define all models here to avoid circular imports
class gDriveCreds(BASE):
    """SQLAlchemy model for storing user Google Drive credentials."""

    __tablename__ = 'gDrive'
    chat_id = Column(BigInteger, primary_key=True)
    credential_string = Column(LargeBinary, nullable=True)

    def __init__(self, chat_id: int):
        self.chat_id = chat_id


class ParentID(BASE):
    """SQLAlchemy model for storing user parent folder preferences."""

    __tablename__ = 'ParentID'
    chat_id = Column(BigInteger, primary_key=True)
    parent_id = Column(String, nullable=False)

    def __init__(self, chat_id: int, parent_id: str) -> None:
        self.chat_id = chat_id
        self.parent_id = parent_id


def start() -> scoped_session:
    try:
        engine = create_engine(DATABASE_URL)
        BASE.metadata.bind = engine
        BASE.metadata.create_all(engine)
        return scoped_session(sessionmaker(bind=engine, autoflush=False))
    except ValueError:
        LOGGER.error('Invalid DATABASE_URL : Exiting now.')
        exit(1)


# Create SESSION after models are defined
SESSION = start()
