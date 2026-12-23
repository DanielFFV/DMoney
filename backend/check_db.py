import sqlite3
conn = sqlite3.connect('fincontrol.db')
cursor = conn.cursor()

# List all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tables:", cursor.fetchall())

# Check indexes on email_ingestion_logs
cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='email_ingestion_logs'")
print("Indexes on email_ingestion_logs:")
for row in cursor.fetchall():
    print(row)

# Check table schema
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='email_ingestion_logs'")
for row in cursor.fetchall():
    print(row)

# Check alembic version
cursor.execute("SELECT * FROM alembic_version")
print("Alembic version:", cursor.fetchall())

conn.close()