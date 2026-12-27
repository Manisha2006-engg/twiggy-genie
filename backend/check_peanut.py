
import sqlite3

connection = sqlite3.connect("twiggy.db")
cursor = connection.cursor()

cursor.execute("""
    SELECT id, name, veg_type, allergens
    FROM dataset_dishes
    WHERE allergens LIKE '%peanut%'
    LIMIT 5
""")

for dish in cursor.fetchall():
    print(dish)

connection.close()
