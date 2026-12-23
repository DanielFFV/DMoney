import sqlite3
conn = sqlite3.connect('fincontrol.db')
cursor = conn.cursor()

# Check cash_flows table for check constraint
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='cash_flows'")
for row in cursor.fetchall():
    print('cash_flows:', row[0])

# Check debts table for minimum_payment_pct
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='debts'")
for row in cursor.fetchall():
    print('debts:', row[0])

# Check email_ingestion_logs indexes
cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='email_ingestion_logs'")
print('\nIndexes on email_ingestion_logs:')
for row in cursor.fetchall():
    print(row)

conn.close()