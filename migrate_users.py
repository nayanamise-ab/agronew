
import sqlite3
from pathlib import Path

# Connect to your existing database
db_path = Path(__file__).parent / "instance" / "smartfarm.db"
conn = sqlite3.connect(db_path)

try:
    # Disable foreign-key checks temporarily for the table rebuild
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("BEGIN")

    # Create the updated User table
    conn.execute("""
        CREATE TABLE user_new (
            id INTEGER NOT NULL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(120) NOT NULL,
            password_hash VARCHAR(256) NOT NULL,
            role VARCHAR(20) NOT NULL,
            CONSTRAINT unique_email_role UNIQUE (email, role)
        )
    """)

    # Copy all existing user records
    conn.execute("""
        INSERT INTO user_new
        (id, name, email, password_hash, role)
        SELECT id, name, email, password_hash, role
        FROM user
    """)

    # Replace the old table
    conn.execute("DROP TABLE user")
    conn.execute("ALTER TABLE user_new RENAME TO user")

    conn.commit()

    print("Database updated successfully!")

except Exception as error:
    conn.rollback()
    print("Migration failed:", error)

finally:
    conn.execute("PRAGMA foreign_keys = ON")
    conn.close()
