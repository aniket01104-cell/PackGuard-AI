from sqlalchemy import inspect

from backend.database import Base, engine
from backend import models


def initialize_database():

    print("Creating PackGuard AI database tables...")

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    print("\nDatabase tables:")

    for table in sorted(tables):
        print("-", table)

    print("\nTotal tables:", len(tables))
    print("Database initialization completed.")


if __name__ == "__main__":
    initialize_database()