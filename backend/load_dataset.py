
import json
import sqlite3
from pathlib import Path

# Project root and dataset paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "twiggy_genie_v1"
DB_PATH = BASE_DIR / "twiggy.db"


def load_dataset():
    restaurants_file = DATA_DIR / "restaurants.json"
    dishes_file = DATA_DIR / "dishes.json"

    if not restaurants_file.exists() or not dishes_file.exists():
        print("Dataset files not found!")
        print("Check: data/twiggy_genie_v1/")
        return

    with open(restaurants_file, "r", encoding="utf-8") as file:
        restaurants = json.load(file)

    with open(dishes_file, "r", encoding="utf-8") as file:
        dishes = json.load(file)

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("PRAGMA foreign_keys = ON")

    for r in restaurants:
        cursor.execute("""
            INSERT OR REPLACE INTO dataset_restaurants
            (id, name, city, cuisine, description, lat, lng,
             rating, open_hours, is_open, price_band)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r["id"], r["name"], r["city"], r["cuisine"],
            r.get("description", ""), r.get("lat"), r.get("lng"),
            r.get("rating"), r.get("open_hours"),
            int(r.get("is_open", False)), r.get("price_band")
        ))

    for d in dishes:
        allergens = d.get("allergens", [])
        if isinstance(allergens, list):
            allergens = ";".join(allergens)

        cursor.execute("""
            INSERT OR REPLACE INTO dataset_dishes
            (id, restaurant_id, name, veg_type, jain_friendly,
             spice_level, allergens, price, prep_minutes, rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            d["id"], d["restaurant_id"], d["name"],
            d.get("veg_type"), int(d.get("jain_friendly", False)),
            d.get("spice_level"), allergens, d.get("price"),
            d.get("prep_minutes"), d.get("rating")
        ))

    connection.commit()

    restaurant_count = cursor.execute(
        "SELECT COUNT(*) FROM dataset_restaurants"
    ).fetchone()[0]

    dish_count = cursor.execute(
        "SELECT COUNT(*) FROM dataset_dishes"
    ).fetchone()[0]

    connection.close()

    print("Dataset loaded successfully!")
    print("Restaurants:", restaurant_count)
    print("Dishes:", dish_count)


if __name__ == "__main__":
    load_dataset()
