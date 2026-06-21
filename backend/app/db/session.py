from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL)
#这一行是知道怎么连接数据库的地方，他解析DATABASE_URL(host/port/用户名/密码/数据库名)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
