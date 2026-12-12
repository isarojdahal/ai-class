import json
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langfuse import get_client as get_langfuse_client
from langfuse.langchain import CallbackHandler as LangfuseCallbackHandler

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env", override=True)

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Enable LangSmith observability automatically when LANGSMITH_API_KEY is configured
if os.getenv("LANGSMITH_API_KEY"):
    os.environ.setdefault("LANGSMITH_TRACING", "true")
    os.environ.setdefault("LANGSMITH_PROJECT", "agentic-ecommerce")
LANGSMITH_ENABLED = os.getenv("LANGSMITH_TRACING", "").lower() == "true" and bool(os.getenv("LANGSMITH_API_KEY"))

# Enable Langfuse observability automatically when Langfuse keys are configured
LANGFUSE_ENABLED = bool(os.getenv("LANGFUSE_SECRET_KEY") and os.getenv("LANGFUSE_PUBLIC_KEY"))
if LANGFUSE_ENABLED:
    os.environ.setdefault("LANGFUSE_BASE_URL", "http://localhost:3000")

PRODUCTS = [
    {"id": 1, "name": "Wireless Headphones", "price": 79.0, "category": "Audio", "emoji": "🎧"},
    {"id": 2, "name": "Mechanical Keyboard", "price": 119.0, "category": "Accessories", "emoji": "⌨️"},
    {"id": 3, "name": "USB-C Multiport Hub", "price": 39.0, "category": "Accessories", "emoji": "🔌"},
    {"id": 4, "name": "Ceramic Coffee Mug", "price": 16.0, "category": "Lifestyle", "emoji": "☕"},
    {"id": 5, "name": "LED Desk Lamp", "price": 45.0, "category": "Workspace", "emoji": "💡"},
    {"id": 6, "name": "Minimal Notebook Set", "price": 18.0, "category": "Stationery", "emoji": "📓"},
]
PRODUCTS_BY_ID = {p["id"]: p for p in PRODUCTS}


def extract_text(message) -> str:
    text = getattr(message, "text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [p.get("text", "") for p in content if isinstance(p, dict) and p.get("text")]
        return "\n".join(parts).strip()
    return str(content)


def build_cart_summary(cart: list[dict]) -> dict:
    items = []
    total = 0.0
    for entry in cart:
        product = PRODUCTS_BY_ID.get(entry["product_id"])
        if not product:
            continue
        subtotal = round(product["price"] * entry["qty"], 2)
        total = round(total + subtotal, 2)
        items.append({
            "product_id": product["id"],
            "name": product["name"],
            "price": product["price"],
            "qty": entry["qty"],
            "subtotal": subtotal,
        })
    return {"items": items, "total": total}


def run_shop_agent(prompt: str, cart: list[dict], orders: list[dict], history: list[dict]) -> dict:
    if not API_KEY or API_KEY == "your-gemini-api-key-here":
        raise ValueError("Set a valid GEMINI_API_KEY in root .env")

    cart_state = [
        {"product_id": int(c["product_id"]), "qty": int(c["qty"])}
        for c in cart
        if int(c.get("qty", 0)) > 0 and int(c["product_id"]) in PRODUCTS_BY_ID
    ]
    orders_state = list(orders)

    @tool
    def list_products() -> list[dict]:
        """List all available products in the store with their id, name, price, and category."""
        return PRODUCTS

    @tool
    def view_cart() -> dict:
        """View current shopping cart items, quantities, subtotals, and total price."""
        return build_cart_summary(cart_state)

    @tool
    def add_to_cart(product_id: int, qty: int = 1) -> dict:
        """Add a product to the cart or increase its quantity by qty."""
        if product_id not in PRODUCTS_BY_ID:
            return {"error": f"Product {product_id} not found"}
        if qty <= 0:
            return {"error": "qty must be positive"}
        for entry in cart_state:
            if entry["product_id"] == product_id:
                entry["qty"] += qty
                return build_cart_summary(cart_state)
        cart_state.append({"product_id": product_id, "qty": qty})
        return build_cart_summary(cart_state)

    @tool
    def update_cart_qty(product_id: int, qty: int) -> dict:
        """Set the exact quantity of a product in the cart. If qty <= 0, removes the item."""
        if product_id not in PRODUCTS_BY_ID:
            return {"error": f"Product {product_id} not found"}
        for i, entry in enumerate(cart_state):
            if entry["product_id"] == product_id:
                if qty <= 0:
                    cart_state.pop(i)
                else:
                    entry["qty"] = qty
                return build_cart_summary(cart_state)
        if qty > 0:
            cart_state.append({"product_id": product_id, "qty": qty})
        return build_cart_summary(cart_state)

    @tool
    def remove_from_cart(product_id: int) -> dict:
        """Remove a product completely from the cart."""
        for i, entry in enumerate(cart_state):
            if entry["product_id"] == product_id:
                cart_state.pop(i)
                break
        return build_cart_summary(cart_state)

    @tool
    def confirm_payment(customer_name: str = "Guest", payment_method: str = "Demo Card") -> dict:
        """Confirm dummy payment for all items currently in the cart, creating a paid order and clearing the cart."""
        summary = build_cart_summary(cart_state)
        if not summary["items"]:
            return {"error": "Cart is empty. Add items before confirming payment."}
        next_id = max((int(o.get("id", 0)) for o in orders_state), default=1000) + 1
        order = {
            "id": next_id,
            "customer_name": customer_name.strip() or "Guest",
            "payment_method": payment_method.strip() or "Demo Card",
            "items": summary["items"],
            "total": summary["total"],
            "status": "Paid (Demo)",
            "created_at": datetime.now().strftime("%H:%M:%S"),
        }
        orders_state.insert(0, order)
        cart_state.clear()
        return order

    @tool
    def list_orders() -> list[dict]:
        """List past confirmed orders."""
        return orders_state

    model = ChatGoogleGenerativeAI(model=MODEL_NAME, api_key=API_KEY)
    agent = create_agent(
        model=model,
        tools=[
            list_products,
            view_cart,
            add_to_cart,
            update_cart_qty,
            remove_from_cart,
            confirm_payment,
            list_orders,
        ],
        system_prompt=(
            "You are a concise ecommerce shopping assistant. "
            "Use the provided tools to browse products, add/update/remove cart items, check cart totals, "
            "and confirm dummy payments when the user asks. "
            "Always call list_products if you are unsure of a product_id, and view_cart before modifying quantities if needed. "
            "Keep replies short and helpful."
        ),
    )
    # add 2 usb on my cart

    chat_messages = []
    for msg in history[-6:]:
        role = msg.get("role")
        content = str(msg.get("content", "")).strip()
        if role in ("user", "assistant") and content:
            chat_messages.append({"role": role, "content": content})
    chat_messages.append({"role": "user", "content": prompt})

    callbacks = [LangfuseCallbackHandler()] if LANGFUSE_ENABLED else []

    try:
        result = agent.invoke(
            {"messages": chat_messages},
            config={
                "run_name": "agentic-ecommerce-turn",
                "tags": ["agentic-ecommerce"],
                "metadata": {
                    "cart_items_before": len(cart_state),
                    "orders_before": len(orders_state),
                },
                "callbacks": callbacks,
            },
        )
    finally:
        if LANGFUSE_ENABLED:
            get_langfuse_client().flush()
    messages = result["messages"]

    # Collect tool calls made during this turn only (after the input messages)
    tool_calls = []
    for msg in messages[len(chat_messages):]:
        for tc in getattr(msg, "tool_calls", None) or []:
            tool_calls.append({"name": tc["name"], "args": tc["args"]})

    return {
        "reply": extract_text(messages[-1]),
        "cart": cart_state,
        "orders": orders_state,
        "tool_calls": tool_calls,
    }


class ShopHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            html = (BASE_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if self.path == "/api/products":
            self._send_json(200, {"products": PRODUCTS})
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/agent":
            self._send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            prompt = str(data.get("prompt", "")).strip()
            if not prompt:
                self._send_json(400, {"error": "Prompt is required"})
                return
            result = run_shop_agent(
                prompt=prompt,
                cart=data.get("cart", []),
                orders=data.get("orders", []),
                history=data.get("history", []),
            )
            self._send_json(200, result)
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8001"))
    server = ThreadingHTTPServer(("127.0.0.1", port), ShopHandler)
    print(f"Agentic Ecommerce running at http://127.0.0.1:{port}")
    if LANGSMITH_ENABLED:
        print(f"LangSmith tracing: enabled (project={os.getenv('LANGSMITH_PROJECT')})")
    else:
        print("LangSmith tracing: disabled (set LANGSMITH_API_KEY in root .env to enable)")
    if LANGFUSE_ENABLED:
        print(f"Langfuse tracing: enabled (host={os.getenv('LANGFUSE_BASE_URL')})")
    else:
        print("Langfuse tracing: disabled (set LANGFUSE_SECRET_KEY & LANGFUSE_PUBLIC_KEY in root .env to enable)")
    server.serve_forever()
