
from sqlalchemy import inspect, text

from backend.database import Base, engine
from backend import models


def initialize_database():

    print("Initializing PackGuard AI database...")

    with engine.begin() as connection:

        Base.metadata.create_all(bind=connection)

        print("Creating or updating database tables...")

        connection.execute(
            text(
                """
                ALTER TABLE artworks
                ADD COLUMN IF NOT EXISTS
                is_archived BOOLEAN NOT NULL DEFAULT FALSE
                """
            )
        )

        connection.execute(
            text(
                """
                ALTER TABLE artwork_versions
                ADD COLUMN IF NOT EXISTS
                product_snapshot JSON
                """
            )
        )

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    print("\nDatabase tables:")

    for table in sorted(tables):
        print("-", table)

    print("\nArtwork archive column initialized.")
    print("Product snapshot column initialized.")

    print("\nTotal tables:", len(tables))
    print("Database initialization completed successfully.")


if __name__ == "__main__":
    initialize_database()
