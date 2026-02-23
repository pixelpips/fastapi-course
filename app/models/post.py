from sqlalchemy import TIMESTAMP, Column, Integer, String, Boolean, text

from app.config.database import Base


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, nullable=False, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False)
    published = Column(Boolean, default=True)
    createdAt = Column(TIMESTAMP(timezone=True),
                       nullable=False, server_default=text('now()'))
