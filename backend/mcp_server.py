
import os
import httpx
from fastmcp import FastMCP

mcp = FastMCP("Twiggy Genie")

# Local and Render API configuration
API_PORT = os.getenv("PORT", "8000")
API_BASE = os.getenv(
    "API_BASE_URL",
    f"http://127.0.0.1:{API_PORT}"
)


async def api_get(path: str, params: dict = None):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE}{path}",
            params=params,
            timeout=30
        )
        response.raise_for_status()
        return response.json()


async def api_post(path: str, data: dict):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE}{path}",
            json=data,
            timeout=30
        )
        response.raise_for_status()
        return response.json()


# 1. Search restaurants
@mcp.tool()
async def search_restaurants(
    city: str = "",
    cuisine: str = "",
    veg_only: bool = False
):
    """Search restaurants by city, cuisine and vegetarian availability."""
    params = {
        "city": city or None,
        "cuisine": cuisine or None,
        "veg_only": veg_only
    }
    return await api_get("/dataset/restaurants", params)


# 2. Get menu
@mcp.tool()
async def get_menu(restaurant_id: str, veg_only: bool = False):
    """Get dishes available at a restaurant."""
    return await api_get(
        f"/dataset/restaurants/{restaurant_id}/menu",
        {"veg_only": veg_only}
    )


# 3. Get user profile
@mcp.tool()
async def get_user_profile(user_id: str):
    """Get the user's diet, allergens, budget and delivery address."""
    return await api_get(f"/auth/profile/{user_id}")


# 4. Add to cart
@mcp.tool()
async def add_to_cart(user_id: str, dish_id: str, quantity: int = 1):
    """Add a dish to the user's cart."""
    return await api_post(
        "/cart/add",
        {
            "user_id": user_id,
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


# 5. View cart
@mcp.tool()
async def view_cart(user_id: str):
    """View the user's active shopping cart."""
    return await api_get(f"/cart/{user_id}")


# 6. Remove specified quantity from cart
@mcp.tool()
async def remove_from_cart(
    user_id: str,
    dish_id: str,
    quantity: int = 1
):
    """Remove a specified quantity of a dish from the user's active cart."""
    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{API_BASE}/cart/{user_id}/remove/{dish_id}",
            params={"quantity": quantity},
            timeout=30
        )
        response.raise_for_status()
        return response.json()


# 7. Preview order
@mcp.tool()
async def preview_order(
    user_id: str,
    diet: str,
    allergens: list[str],
    budget: float
):
    """Preview the cart and get a confirmation ID before ordering."""
    return await api_post(
        "/order/preview",
        {
            "user_id": user_id,
            "diet": diet,
            "allergens": allergens,
            "budget": budget
        }
    )


# 8. Place order
@mcp.tool()
async def place_order(user_id: str, confirmation_id: str):
    """Place an order using a valid preview confirmation ID."""
    return await api_post(
        "/order/place",
        {
            "user_id": user_id,
            "confirmation_id": confirmation_id
        }
    )


# 9. Track order
@mcp.tool()
async def track_order(order_id: int, user_id: str):
    """Track an order belonging to the user."""
    return await api_get(
        f"/order/track/{order_id}",
        {"user_id": user_id}
    )


# 10. Cancel order
@mcp.tool()
async def cancel_order(order_id: int, user_id: str):
    """Cancel an eligible order belonging to the user."""
    return await api_post(
        f"/order/cancel/{order_id}?user_id={user_id}",
        {}
    )


if __name__ == "__main__":
    mcp.run()
