import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL environment variable is required")
    # Neon and some hosts use postgres://; psycopg2 expects postgresql://
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


class database_setup(object):
    def __init__(self):
        self.conn = psycopg2.connect(get_database_url())
        self.cursor = self.conn.cursor()

    def create_tables(self):
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                phone TEXT PRIMARY KEY,
                fname VARCHAR(50) NOT NULL,
                lname VARCHAR(50) NOT NULL,
                password VARCHAR(256) NOT NULL,
                role VARCHAR(10) NOT NULL CHECK (role IN ('farmer', 'vet')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS service_requests (
                id SERIAL PRIMARY KEY,
                farmer_phone TEXT NOT NULL REFERENCES users(phone),
                vet_name TEXT,
                animal_type VARCHAR(50) NOT NULL,
                problem_summary TEXT NOT NULL,
                location_text TEXT NOT NULL,
                preferred_date DATE,
                preferred_time TIME,
                status VARCHAR(20) NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'declined', 'completed')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.conn.commit()

    def close(self):
        self.cursor.close()
        self.conn.close()
