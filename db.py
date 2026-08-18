import datetime as dt
from sqlalchemy import (create_engine, Column, Integer, String, DateTime,
                         Boolean, Text)
from sqlalchemy.orm import declarative_base, sessionmaker

import config

engine = create_engine(f"sqlite:///{config.DB_PATH}", echo=False)
Session = sessionmaker(bind=engine)
Base = declarative_base()


class Job(Base):
    """A source video that has been (or will be) split into clips."""
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    source_url = Column(String, nullable=False)
    title = Column(String, default="")
    status = Column(String, default="pending")  # pending, downloaded, split, done, error
    error_message = Column(Text, default="")
    created_at = Column(DateTime, default=dt.datetime.utcnow)


class Clip(Base):
    """A single ~60s clip queued for posting."""
    __tablename__ = "clips"
    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, nullable=False)
    file_path = Column(String, nullable=False)
    public_url = Column(String, default="")
    caption = Column(Text, default="")
    order_index = Column(Integer, default=0)
    scheduled_for = Column(DateTime, nullable=True)
    posted_instagram = Column(Boolean, default=False)
    posted_tiktok = Column(Boolean, default=False)
    status = Column(String, default="queued")  # queued, posting, posted, error
    error_message = Column(Text, default="")
    created_at = Column(DateTime, default=dt.datetime.utcnow)


def init_db():
    Base.metadata.create_all(engine)


def get_session():
    return Session()
