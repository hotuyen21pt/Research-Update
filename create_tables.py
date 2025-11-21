# create_tables.py
from database import Base, engine
import models  # import tất cả các model để Base.metadata biết các bảng

Base.metadata.create_all(bind=engine)
print("All tables created!")
