from backend.load_dataset import load_dataset
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.agent import chat
from pydantic import BaseModel, Field
from backend.database import get_connection, create_tables
import uuid
import hashlib
from datetime import datetime, timedelta

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering application",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- STARTUP ----------------

@app.on_event("startup")
def startup():
    create_tables()


@app.on_event("startup")
def startup():
    create_tables()
    load_dataset()


# ---------------- DATA MODELS ----------------

class Restaurant(BaseModel):
    name: str
    location: str
    cuisine: str


class FoodItem(BaseModel):
    name: str
    description: str
    price: float
    is_vegetarian: bool = False
    is_spicy: bool = False


class CartItemRequest(BaseModel):
    user_id: str
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=100)


class PreviewOrderRequest(BaseModel):
    user_id: str
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    budget: float = Field(gt=0)



class PlaceOrderRequest(BaseModel):
    user_id: str
    confirmation_id: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str
    address: str
    diet: str = "non-veg"
    allergens: list[str] = []
    budget: float = 1000


class LoginRequest(BaseModel):
    email: str
    password: str

class UpdateProfileRequest(BaseModel):
    address: str
    diet: str
    allergens: list[str] = Field(default_factory=list)
    budget: float = Field(gt=0)


# ---------------- HOME APIs ----------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "Running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "Twiggy Genie"
    }


# ---------------- EXISTING RESTAURANT APIs ----------------

@app.post("/restaurants")
def add_restaurant(restaurant: Restaurant):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO restaurants (name, location, cuisine)
            VALUES (?, ?, ?)
            """,
            (restaurant.name, restaurant.location, restaurant.cuisine)
        )

        connection.commit()

        return {
            "message": "Restaurant added successfully",
            "restaurant_id": cursor.lastrowid
        }
    finally:
        connection.close()


@app.get("/restaurants")
def get_restaurants():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT * FROM restaurants")
        restaurants = [dict(row) for row in cursor.fetchall()]

        return {"restaurants": restaurants}
    finally:
        connection.close()


@app.post("/restaurants/{restaurant_id}/menu")
def add_menu_item(restaurant_id: int, food: FoodItem):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM restaurants WHERE id = ?",
            (restaurant_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        cursor.execute(
            """
            INSERT INTO menu_items
            (restaurant_id, name, description, price,
             is_vegetarian, is_spicy)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                restaurant_id,
                food.name,
                food.description,
                food.price,
                int(food.is_vegetarian),
                int(food.is_spicy)
            )
        )

        connection.commit()

        return {
            "message": "Food item added successfully",
            "food_id": cursor.lastrowid
        }
    finally:
        connection.close()


@app.get("/restaurants/{restaurant_id}/menu")
def get_old_menu(restaurant_id: int):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (restaurant_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        cursor.execute(
            "SELECT * FROM menu_items WHERE restaurant_id = ?",
            (restaurant_id,)
        )

        menu = [dict(row) for row in cursor.fetchall()]

        return {
            "restaurant_id": restaurant_id,
            "menu": menu
        }
    finally:
        connection.close()


# ---------------- DATASET RESTAURANT APIs ----------------

@app.get("/dataset/restaurants")
def get_dataset_restaurants(
    city: str = None,
    cuisine: str = None,
    veg_only: bool = False
):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        query = "SELECT * FROM dataset_restaurants WHERE 1=1"
        params = []

        if city:
            query += " AND LOWER(city) = LOWER(?)"
            params.append(city)

        if cuisine:
            query += " AND LOWER(cuisine) = LOWER(?)"
            params.append(cuisine)

        cursor.execute(query, params)
        restaurants = [dict(row) for row in cursor.fetchall()]

        if veg_only:
            filtered = []

            for restaurant in restaurants:
                cursor.execute(
                    """
                    SELECT COUNT(*) FROM dataset_dishes
                    WHERE restaurant_id = ?
                    AND LOWER(veg_type) = 'veg'
                    """,
                    (restaurant["id"],)
                )

                if cursor.fetchone()[0] > 0:
                    filtered.append(restaurant)

            restaurants = filtered

        return {
            "count": len(restaurants),
            "restaurants": restaurants
        }
    finally:
        connection.close()


@app.get("/dataset/restaurants/{restaurant_id}")
def get_dataset_restaurant(restaurant_id: str):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM dataset_restaurants WHERE id = ?",
            (restaurant_id,)
        )

        restaurant = cursor.fetchone()

        if restaurant is None:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        return {"restaurant": dict(restaurant)}
    finally:
        connection.close()


@app.get("/dataset/restaurants/{restaurant_id}/menu")
def get_dataset_menu(
    restaurant_id: str,
    veg_only: bool = False
):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM dataset_restaurants WHERE id = ?",
            (restaurant_id,)
        )

        restaurant = cursor.fetchone()

        if restaurant is None:
            raise HTTPException(status_code=404, detail="Restaurant not found")

        query = """
            SELECT * FROM dataset_dishes
            WHERE restaurant_id = ?
        """
        params = [restaurant_id]

        if veg_only:
            query += " AND LOWER(veg_type) = 'veg'"

        cursor.execute(query, params)
        menu = [dict(row) for row in cursor.fetchall()]

        return {
            "restaurant_id": restaurant_id,
            "restaurant_name": restaurant["name"],
            "count": len(menu),
            "menu": menu
        }
    finally:
        connection.close()


# ---------------- DISH SEARCH API ----------------

@app.get("/dataset/dishes/search")
def search_dishes(
    name: str,
    city: str = None
):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        query = """
            SELECT d.*, r.name AS restaurant_name, r.city
            FROM dataset_dishes d
            JOIN dataset_restaurants r
            ON d.restaurant_id = r.id
            WHERE LOWER(d.name) LIKE LOWER(?)
        """
        params = [f"%{name}%"]

        if city:
            query += " AND LOWER(r.city) = LOWER(?)"
            params.append(city)

        cursor.execute(query, params)
        dishes = [dict(row) for row in cursor.fetchall()]

        return {
            "count": len(dishes),
            "dishes": dishes
        }
    finally:
        connection.close()


# ---------------- CART APIs ----------------


@app.post("/cart/add")
def add_to_cart(item: CartItemRequest):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # 1. Check whether dish exists
        cursor.execute(
            "SELECT * FROM dataset_dishes WHERE id = ?",
            (item.dish_id,)
        )

        dish = cursor.fetchone()

        if dish is None:
            raise HTTPException(
                status_code=404,
                detail="Dish not found"
            )

        # 2. Get user's food preferences
        cursor.execute(
            """
            SELECT diet, allergens
            FROM users
            WHERE user_id = ?
            """,
            (item.user_id,)
        )

        user = cursor.fetchone()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User profile not found. Please sign up first."
            )

        # 3. Check diet restrictions
        user_diet = user["diet"].lower()
        dish_diet = dish["veg_type"].lower()

        if user_diet == "veg" and dish_diet != "veg":
            raise HTTPException(
                status_code=400,
                detail="This dish does not match your vegetarian diet."
            )

        if user_diet == "jain":
            if dish_diet != "veg" or not dish["jain_friendly"]:
                raise HTTPException(
                    status_code=400,
                    detail="This dish is not suitable for a Jain diet."
                )

        # 4. Check allergen restrictions
       
        # 4. Check allergen restrictions
        def normalize_allergen(value):
            value = value.strip().lower()
            aliases = {
                "peanuts": "peanut",
                "nuts": "nut"
            }
            return aliases.get(value, value)

        user_allergens = {
            normalize_allergen(a)
            for a in (user["allergens"] or "").split(";")
            if a.strip()
        }

        dish_allergens = {
            normalize_allergen(a)
            for a in (dish["allergens"] or "").split(";")
            if a.strip()
        }

        matched_allergens = user_allergens.intersection(
            dish_allergens
        )

        if matched_allergens:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Dish contains your allergen: "
                    + ", ".join(sorted(matched_allergens))
                )
            )

        # 5. Find user's active cart
        cursor.execute(
            """
            SELECT id FROM carts
            WHERE user_id = ? AND status = 'active'
            ORDER BY id DESC LIMIT 1
            """,
            (item.user_id,)
        )

        cart = cursor.fetchone()

        if cart is None:
            cursor.execute(
                """
                INSERT INTO carts (user_id, status)
                VALUES (?, 'active')
                """,
                (item.user_id,)
            )
            cart_id = cursor.lastrowid
        else:
            cart_id = cart["id"]

        # 6. Check whether dish already exists in cart
        cursor.execute(
            """
            SELECT id, quantity FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
            """,
            (cart_id, item.dish_id)
        )

        existing_item = cursor.fetchone()

        if existing_item:
            new_quantity = (
                existing_item["quantity"] + item.quantity
            )

            if new_quantity > 100:
                raise HTTPException(
                    status_code=400,
                    detail="Maximum quantity is 100"
                )

            cursor.execute(
                "UPDATE cart_items SET quantity = ? WHERE id = ?",
                (new_quantity, existing_item["id"])
            )
        else:
            if item.quantity > 100:
                raise HTTPException(
                    status_code=400,
                    detail="Maximum quantity is 100"
                )

            cursor.execute(
                """
                INSERT INTO cart_items (cart_id, dish_id, quantity)
                VALUES (?, ?, ?)
                """,
                (cart_id, item.dish_id, item.quantity)
            )

        connection.commit()

        return {
            "message": "Dish added to cart successfully",
            "cart_id": cart_id,
            "dish_id": item.dish_id,
            "dish_name": dish["name"],
            "quantity": (
                existing_item["quantity"] + item.quantity
                if existing_item else item.quantity
            )
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



@app.get("/cart/{user_id}")
def view_cart(user_id: str):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id FROM carts
            WHERE user_id = ? AND status = 'active'
            ORDER BY id DESC LIMIT 1
            """,
            (user_id,)
        )

        cart = cursor.fetchone()

        if cart is None:
            return {
                "user_id": user_id,
                "cart_id": None,
                "items": [],
                "total": 0
            }

        cart_id = cart["id"]

        cursor.execute(
            """
            SELECT
                ci.dish_id,
                d.name,
                d.veg_type,
                d.price,
                ci.quantity,
                (d.price * ci.quantity) AS subtotal,
                d.allergens
            FROM cart_items ci
            JOIN dataset_dishes d ON ci.dish_id = d.id
            WHERE ci.cart_id = ?
            """,
            (cart_id,)
        )

        items = [dict(row) for row in cursor.fetchall()]
        total = sum(item["subtotal"] for item in items)

        return {
            "user_id": user_id,
            "cart_id": cart_id,
            "items": items,
            "total": round(total, 2)
        }
    finally:
        connection.close()




# ---------------- REMOVE CART ITEM API ----------------

# ---------------- REMOVE CART ITEM API ----------------

@app.delete("/cart/{user_id}/remove/{dish_id}")
def remove_cart_item(
    user_id: str,
    dish_id: str,
    quantity: int = 1
):
    if quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero"
        )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id FROM carts
            WHERE user_id = ? AND status = 'active'
            ORDER BY id DESC LIMIT 1
            """,
            (user_id,)
        )

        cart = cursor.fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Active cart not found"
            )

        cart_id = cart["id"]

        cursor.execute(
            """
            SELECT id, quantity FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
            """,
            (cart_id, dish_id)
        )

        item = cursor.fetchone()

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Dish not found in cart"
            )

        current_quantity = item["quantity"]

        if quantity >= current_quantity:
            cursor.execute(
                """
                DELETE FROM cart_items
                WHERE cart_id = ? AND dish_id = ?
                """,
                (cart_id, dish_id)
            )
            remaining_quantity = 0
        else:
            remaining_quantity = current_quantity - quantity

            cursor.execute(
                """
                UPDATE cart_items
                SET quantity = ?
                WHERE cart_id = ? AND dish_id = ?
                """,
                (remaining_quantity, cart_id, dish_id)
            )

        connection.commit()

        return {
            "message": "Cart quantity updated successfully",
            "user_id": user_id,
            "dish_id": dish_id,
            "removed_quantity": min(quantity, current_quantity),
            "remaining_quantity": remaining_quantity
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# ---------------- PREVIEW ORDER API ----------------


@app.post("/order/preview")
def preview_order(request: PreviewOrderRequest):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # 1. Get actual user profile from database
        cursor.execute(
            """
            SELECT diet, allergens, budget
            FROM users
            WHERE user_id = ?
            """,
            (request.user_id,)
        )

        user = cursor.fetchone()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User profile not found. Please sign up first."
            )

        requested_diet = (user["diet"] or "non-veg").strip().lower()
        user_budget = float(user["budget"] or 1000)

        if requested_diet not in ["veg", "non-veg", "jain"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid diet in user profile"
            )

        # Normalize allergens (peanuts = peanut)
        def normalize_allergen(value):
            value = value.strip().lower()
            aliases = {
                "peanuts": "peanut",
                "nuts": "nut"
            }
            return aliases.get(value, value)

        user_allergens = {
            normalize_allergen(a)
            for a in (user["allergens"] or "").split(";")
            if a.strip()
        }

        # 2. Find active cart
        cursor.execute(
            """
            SELECT id FROM carts
            WHERE user_id = ? AND status = 'active'
            ORDER BY id DESC LIMIT 1
            """,
            (request.user_id,)
        )

        cart = cursor.fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart is empty"
            )

        cart_id = cart["id"]

        # 3. Get cart items and restaurant information
        cursor.execute(
            """
            SELECT
                d.id AS dish_id,
                d.name AS dish_name,
                d.veg_type,
                d.price,
                d.allergens,
                d.jain_friendly,
                ci.quantity,
                r.name AS restaurant_name,
                r.is_open
            FROM cart_items ci
            JOIN dataset_dishes d ON ci.dish_id = d.id
            JOIN dataset_restaurants r ON d.restaurant_id = r.id
            WHERE ci.cart_id = ?
            """,
            (cart_id,)
        )

        items = [dict(row) for row in cursor.fetchall()]

        if not items:
            raise HTTPException(
                status_code=400,
                detail="Cart is empty"
            )

        # 4. Calculate total
        total = sum(
            item["price"] * item["quantity"]
            for item in items
        )

        # 5. Check user's saved budget
        if total > user_budget:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Cart total exceeds your saved budget",
                    "total": round(total, 2),
                    "budget": user_budget
                }
            )

        # 6. Validate every dish
        for item in items:

            veg_type = (
                item["veg_type"] or ""
            ).strip().lower()

            # Vegetarian restriction
            if requested_diet == "veg" and veg_type != "veg":
                raise HTTPException(
                    status_code=400,
                    detail=f"{item['dish_name']} does not match your vegetarian diet"
                )

            # Jain restriction
            if requested_diet == "jain":
                if veg_type != "veg" or not item["jain_friendly"]:
                    raise HTTPException(
                        status_code=400,
                        detail=f"{item['dish_name']} is not Jain friendly"
                    )

            # Allergen restriction
            dish_allergens = {
                normalize_allergen(a)
                for a in (item["allergens"] or "").split(";")
                if a.strip()
            }

            matched = user_allergens.intersection(dish_allergens)

            if matched:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "Allergen restriction detected",
                        "dish": item["dish_name"],
                        "allergens": sorted(matched)
                    }
                )

            # Restaurant availability
            if not item["is_open"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"{item['restaurant_name']} is currently closed"
                )

        # 7. Generate confirmation ID
        confirmation_id = str(uuid.uuid4())

        expires_at = datetime.utcnow() + timedelta(minutes=10)

        # 8. Save order preview
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS order_previews (
                confirmation_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                cart_id INTEGER NOT NULL,
                total REAL NOT NULL,
                expires_at TEXT NOT NULL,
                status TEXT DEFAULT 'pending'
            )
            """
        )

        cursor.execute(
            """
            INSERT INTO order_previews
            (confirmation_id, user_id, cart_id, total, expires_at, status)
            VALUES (?, ?, ?, ?, ?, 'pending')
            """,
            (
                confirmation_id,
                request.user_id,
                cart_id,
                total,
                expires_at.isoformat()
            )
        )

        connection.commit()

        # 9. Prepare preview response
        preview_items = []

        for item in items:
            preview_items.append({
                "dish_id": item["dish_id"],
                "name": item["dish_name"],
                "quantity": item["quantity"],
                "price": item["price"],
                "subtotal": round(
                    item["price"] * item["quantity"], 2
                ),
                "restaurant": item["restaurant_name"]
            })

        return {
            "message": "Order preview created successfully",
            "user_id": request.user_id,
            "cart_id": cart_id,
            "items": preview_items,
            "total": round(total, 2),
            "budget": user_budget,
            "confirmation_id": confirmation_id,
            "expires_at": expires_at.isoformat(),
            "note": "Please review and explicitly confirm before placing your order."
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



@app.post("/order/place")
def place_order(request: PlaceOrderRequest):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # 1. Check confirmation ID
        cursor.execute("""
            SELECT * FROM order_previews
            WHERE confirmation_id = ?
            AND user_id = ?
            AND status = 'pending'
        """, (request.confirmation_id, request.user_id))

        preview = cursor.fetchone()

        if not preview:
            raise HTTPException(
                status_code=400,
                detail="Invalid or already used confirmation ID"
            )

        # 2. Check expiry
        expires_at = datetime.fromisoformat(preview["expires_at"])

        if datetime.utcnow() > expires_at:
            cursor.execute("""
                UPDATE order_previews
                SET status = 'expired'
                WHERE confirmation_id = ?
            """, (request.confirmation_id,))

            connection.commit()

            raise HTTPException(
                status_code=400,
                detail="Order preview has expired. Please create a new preview."
            )

        # 3. Verify cart still belongs to user
        cursor.execute("""
            SELECT * FROM carts
            WHERE id = ? AND user_id = ? AND status = 'active'
        """, (preview["cart_id"], request.user_id))

        cart = cursor.fetchone()

        if not cart:
            raise HTTPException(
                status_code=400,
                detail="Active cart not found"
            )

        # 4. Create order
        cursor.execute("""
            INSERT INTO orders (user_id, total, status)
            VALUES (?, ?, ?)
        """, (request.user_id, preview["total"], "PLACED"))

        order_id = cursor.lastrowid

        # 5. Close cart
        cursor.execute("""
            UPDATE carts
            SET status = 'ordered'
            WHERE id = ?
        """, (preview["cart_id"],))

        # 6. Mark preview as used
        cursor.execute("""
            UPDATE order_previews
            SET status = 'used'
            WHERE confirmation_id = ?
        """, (request.confirmation_id,))

        connection.commit()

        return {
            "message": "Order placed successfully!",
            "order_id": order_id,
            "user_id": request.user_id,
            "total": preview["total"],
            "status": "PLACED"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@app.get("/order/track/{order_id}")
def track_order(order_id: int, user_id: str):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT id, user_id, total, status
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (order_id, user_id))

        order = cursor.fetchone()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        return {
            "order_id": order["id"],
            "user_id": order["user_id"],
            "total": order["total"],
            "status": order["status"],
            "message": "Order tracking details retrieved successfully"
        }

    finally:
        connection.close()


@app.post("/order/simulate/{order_id}")
def simulate_order(order_id: int, user_id: str):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT id, status
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (order_id, user_id))

        order = cursor.fetchone()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        status_flow = [
            "PLACED",
            "ACCEPTED",
            "PREPARING",
            "OUT_FOR_DELIVERY",
            "DELIVERED"
        ]

        current_status = order["status"]

        if current_status not in status_flow:
            raise HTTPException(
                status_code=400,
                detail="Invalid order status"
            )

        current_index = status_flow.index(current_status)

        if current_index == len(status_flow) - 1:
            return {
                "order_id": order_id,
                "status": current_status,
                "message": "Order already delivered"
            }

        new_status = status_flow[current_index + 1]

        cursor.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ? AND user_id = ?
        """, (new_status, order_id, user_id))

        connection.commit()

        return {
            "order_id": order_id,
            "previous_status": current_status,
            "current_status": new_status,
            "message": "Order status updated successfully"
        }

    finally:
        connection.close()


@app.post("/order/cancel/{order_id}")
def cancel_order(order_id: int, user_id: str):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT id, status
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (order_id, user_id))

        order = cursor.fetchone()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order["status"] not in ["PLACED", "ACCEPTED"]:
            raise HTTPException(
                status_code=400,
                detail="Order cannot be cancelled at this stage"
            )

        cursor.execute("""
            UPDATE orders
            SET status = 'CANCELLED'
            WHERE id = ? AND user_id = ?
        """, (order_id, user_id))

        connection.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order_id,
            "status": "CANCELLED"
        }

    finally:
        connection.close()


@app.post("/auth/signup")
def signup(user: SignupRequest):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Check whether email already exists
        cursor.execute(
            "SELECT email FROM users WHERE email = ?",
            (user.email,)
        )

        existing_user = cursor.fetchone()

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

        # Hash password
        hashed_password = hashlib.sha256(
            user.password.encode()
        ).hexdigest()

        # Generate user ID
        user_id = str(uuid.uuid4())

        # Save user details
        cursor.execute("""
            INSERT INTO users (
                user_id, name, email, password,
                address, diet, allergens, budget
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            user.name,
            user.email,
            hashed_password,
            user.address,
            user.diet,
            ";".join(user.allergens),
            user.budget
        ))

        connection.commit()

        return {
            "message": "User registered successfully",
            "user_id": user_id,
            "name": user.name,
            "email": user.email,
            "diet": user.diet
        }

    finally:
        connection.close()



@app.post("/auth/login")
def login(user: LoginRequest):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM users WHERE email = ?",
            (user.email,)
        )

        existing_user = cursor.fetchone()

        if existing_user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        hashed_password = hashlib.sha256(
            user.password.encode()
        ).hexdigest()

        if hashed_password != existing_user["password"]:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        return {
            "message": "Login successful",
            "user_id": existing_user["user_id"],
            "name": existing_user["name"],
            "email": existing_user["email"],
            "address": existing_user["address"],
            "diet": existing_user["diet"],
            "allergens": existing_user["allergens"].split(";")
                if existing_user["allergens"] else [],
            "budget": existing_user["budget"]
        }

    finally:
        connection.close()



@app.get("/auth/profile/{user_id}")
def get_user_profile(user_id: str):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        )

        user = cursor.fetchone()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        return {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "address": user["address"],
            "diet": user["diet"],
            "allergens": user["allergens"].split(";")
                if user["allergens"] else [],
            "budget": user["budget"]
        }

    finally:
        connection.close()


@app.put("/auth/profile/{user_id}")
def update_user_profile(
    user_id: str,
    profile: UpdateProfileRequest
):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = ?",
            (user_id,)
        )

        user = cursor.fetchone()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        if profile.diet.lower() not in ["veg", "non-veg", "jain"]:
            raise HTTPException(
                status_code=400,
                detail="Diet must be veg, non-veg or jain"
            )

        cursor.execute("""
            UPDATE users
            SET address = ?,
                diet = ?,
                allergens = ?,
                budget = ?
            WHERE user_id = ?
        """, (
            profile.address,
            profile.diet.lower(),
            ";".join(profile.allergens),
            profile.budget,
            user_id
        ))

        connection.commit()

        return {
            "message": "Profile updated successfully",
            "user_id": user_id,
            "address": profile.address,
            "diet": profile.diet.lower(),
            "allergens": profile.allergens,
            "budget": profile.budget
        }

    finally:
        connection.close()


class AgentChatRequest(BaseModel):
    user_id: str
    message: str


@app.post("/agent/chat")
async def agent_chat(request: AgentChatRequest):
    try:
        response = await chat(
            user_message=request.message,
            user_id=request.user_id
        )

        return {
            "user_id": request.user_id,
            "response": response
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(error)}"
        )
