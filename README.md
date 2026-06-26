# Suds & Co. — Subscription Laundry App

A working scaffold for a subscription-based laundry pickup/delivery service.

## Architecture

```
Browser (HTML/JS + Stripe.js)
        │
        ▼
Flask REST API  ──────────────► Stripe (billing, webhooks)
        │
        ▼
SQLite/PostgreSQL (SQLAlchemy)
```

**Why this stack:** Flask keeps the backend simple and easy to extend. Stripe
handles all the hard parts of recurring billing (retries, proration, card
storage/PCI compliance) so you never touch raw card numbers. SQLAlchemy
models map cleanly to a future Postgres database when you outgrow SQLite.

## Data model

| Table | Purpose |
|---|---|
| `users` | Account info + `stripe_customer_id` |
| `plans` | Subscription tiers (price, frequency, loads included) |
| `subscriptions` | Links a user to a plan + Stripe subscription, tracks status |
| `orders` | One pickup→wash→delivery cycle per billing period |
| `addresses` | Pickup/delivery addresses |

## Payment flow (the core logic)

1. **Signup** (`POST /api/auth/signup`) creates a `User` row and a Stripe
   `Customer`.
2. **Subscribe** (`POST /api/subscriptions/subscribe`) creates a Stripe
   `Subscription` against a `Plan`'s `stripe_price_id`, in
   `payment_behavior=default_incomplete` mode — meaning Stripe waits for the
   card to actually be confirmed before activating it.
3. **Frontend** uses Stripe.js/Elements with the returned `client_secret` to
   collect card details and confirm the payment, without your server ever
   seeing the card number.
4. **Webhooks** (`POST /api/webhooks/stripe`) are the source of truth.
   Stripe calls this endpoint on every billing event
   (`invoice.payment_succeeded`, `invoice.payment_failed`,
   `customer.subscription.deleted`) and we update our local `status` field
   accordingly. Never assume a subscription is active just because the
   `/subscribe` call succeeded — always trust the webhook.
5. **Orders** are generated per cycle (`POST /api/orders/create`) for
   scheduling pickups; in production you'd trigger this automatically from
   the `invoice.payment_succeeded` webhook instead of a manual button.

## Setup

```bash
cd laundry_app
pip install -r requirements.txt

export STRIPE_SECRET_KEY=sk_test_...
export STRIPE_WEBHOOK_SECRET=whsec_...
export JWT_SECRET_KEY=some-long-random-string

python app.py
```

Visit `http://localhost:5000`.

### Stripe setup you still need to do
- Create your 3 Products/Prices in the Stripe dashboard (or via API) and
  replace the `stripe_price_id` placeholders in `seed.py`.
- Replace `pk_test_REPLACE_WITH_YOUR_PUBLISHABLE_KEY` in
  `templates/subscribe.html` with your real publishable key.
- Point a Stripe webhook endpoint at `/api/webhooks/stripe` (use the Stripe
  CLI — `stripe listen --forward-to localhost:5000/api/webhooks/stripe` —
  for local testing).

## API reference

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/signup` | – | Create account |
| POST | `/api/auth/login` | – | Get JWT |
| GET | `/api/auth/me` | JWT | Current user |
| GET | `/api/plans/` | – | List plans |
| POST | `/api/subscriptions/subscribe` | JWT | Start billing |
| POST | `/api/subscriptions/cancel` | JWT | Cancel billing |
| GET | `/api/subscriptions/me` | JWT | Current subscription |
| POST | `/api/orders/create` | JWT | Schedule next pickup |
| GET | `/api/orders/me` | JWT | Order history |
| PATCH | `/api/orders/<id>/status` | JWT | Update order status (ops/driver use) |
| POST | `/api/webhooks/stripe` | Stripe sig | Billing event sync |

## Where to go next

- **Driver/ops dashboard**: a separate role-gated view to move orders through
  `picked_up → washing → out_for_delivery → delivered`.
- **Push notifications/SMS**: notify users on pickup and delivery (Twilio).
- **Address management**: full CRUD on `addresses`, default address logic.
- **Background scheduler**: use Celery + Redis to auto-generate orders when
  `invoice.payment_succeeded` fires, instead of the manual button.
- **Mobile app**: this API is framework-agnostic — wrap it with a
  React Native or Flutter client instead of the HTML pages here.
