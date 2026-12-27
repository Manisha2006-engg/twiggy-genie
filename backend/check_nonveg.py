
import sqlite3

connection = sqlite3.connect("twiggy.db")

cursor = connection.cursor()

cursor.execute("""
    SELECT id, name, veg_type
    FROM dataset_dishes
    WHERE veg_type = 'nonveg'
    LIMIT 1
""")

dish = cursor.fetchone()

print(dish)

connection.close()
