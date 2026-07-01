"""Create database tables. Run once after Postgres is up."""
from app.db_con import database_setup

if __name__ == "__main__":
    db = database_setup()
    db.create_tables()
    # Legacy column from older snapshots
    try:
        db.cursor.execute(
            "ALTER TABLE users ADD COLUMN role VARCHAR(10) NOT NULL DEFAULT 'farmer'"
        )
        db.conn.commit()
    except Exception:
        db.conn.rollback()
    db.close()
    print("Ready: tables users, service_requests")
