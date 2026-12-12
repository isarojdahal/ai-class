# Agentic Ecommerce App

Minimal Python ecommerce storefront with manual shopping controls and a top-right navbar AI chat powered by LangChain tools, backed by browser `localStorage`.

- **Manual Mode**: Browse products, add to cart, increase/decrease quantity, remove items, and confirm dummy payment.
- **Top-Right Navbar AI Chat**: Ask the agent to browse products, add/update/remove cart items, check totals, or confirm dummy payment using LangChain tools (`list_products`, `view_cart`, `add_to_cart`, `update_cart_qty`, `remove_from_cart`, `confirm_payment`, `list_orders`).

## Run

Ensure `GEMINI_API_KEY` is set in the root `.env` file (`../.env`). For LangSmith and/or Langfuse observability, also set:

```env
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-langsmith-api-key
LANGSMITH_PROJECT=agentic-ecommerce

LANGFUSE_SECRET_KEY=your-langfuse-secret-key
LANGFUSE_PUBLIC_KEY=your-langfuse-public-key
LANGFUSE_BASE_URL=http://localhost:3000
```

Then run:

```bash
uv run python agentic-ecommerce/app.py
```

Open http://127.0.0.1:8001 in your browser.

## API

### `GET /api/products`

Returns the product catalog.

### `POST /api/agent`

Runs the LangChain shopping agent against the client's current `localStorage` cart and orders.

**Request JSON:**
```json
{
  "prompt": "Add 2 Wireless Headphones and confirm payment with Demo Card",
  "cart": [],
  "orders": [],
  "history": []
}
```

**Response JSON:**
```json
{
  "reply": "Added 2 Wireless Headphones and confirmed your demo payment.",
  "cart": [],
  "orders": [
    {
      "id": 1001,
      "customer_name": "Guest",
      "payment_method": "Demo Card",
      "items": [
        { "product_id": 1, "name": "Wireless Headphones", "price": 79.0, "qty": 2, "subtotal": 158.0 }
      ],
      "total": 158.0,
      "status": "Paid (Demo)",
      "created_at": "19:45:00"
    }
  ],
  "tool_calls": [
    { "name": "list_products", "args": {} },
    { "name": "add_to_cart", "args": { "product_id": 1, "qty": 2 } },
    { "name": "confirm_payment", "args": { "payment_method": "Demo Card" } }
  ]
}
```
