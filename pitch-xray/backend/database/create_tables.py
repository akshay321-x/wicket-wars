
from database.mysql import Base, engine
from database import models


def create_tables():
    print("Creating Pitch X-Ray database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

    print("\nTables:")
    for table_name in Base.metadata.tables:
        print(f"  - {table_name}")


if __name__ == "__main__":
    create_tables()
