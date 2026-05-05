import pyodbc

conn = pyodbc.connect(
    "DRIVER={SQL Server};"
    "SERVER=ALEYNA\\SQLEXPRESS;"
    "DATABASE=ai_news;"
    "Trusted_Connection=yes;"
)

cursor = conn.cursor()

cursor.execute("SELECT * FROM users")
print("Bağlantı başarılı!")

conn.close()