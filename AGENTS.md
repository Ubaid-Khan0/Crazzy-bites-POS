# AGENTS.md — CRAZZY BITES

## Mission

Build the CRAZZY BITES single-shop ordering and owner-management platform. `README.md` is the agreed V1 product source. Work one approved phase at a time.

## Stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, Axios.
- Backend: Python 3.13, FastAPI, SQLAlchemy 2, Pydantic, Alembic.
- Infrastructure: MySQL, Redis, SMTP, private file storage, WebSockets.
- Do not introduce Laravel, PHP, or another backend.

## Working rules

1. Preserve user work and inspect before changing files.
2. Do not invent menu prices, contact details, hours, payment accounts, delivery charges, credentials, or API keys.
3. Keep routes thin and business logic in focused services.
4. Validate all inputs and calculate prices, fees, availability, and payment state on the backend.
5. Use database transactions for order and payment operations.
6. Keep order and payment status separate and snapshot historical order details.
7. Require object-level authorization; never expose private payment evidence or unrelated customer data.
8. Store secrets only in environment variables and never commit `.env`.
9. Add focused automated tests and run relevant checks after every change.
10. Do not add excluded V1 features: coupons, reviews, staff roles, scheduled orders, printing, ingredient inventory, or external customer messaging.

## Security requirements

- One private owner account, no public admin registration.
- Password plus short-lived, hashed, single-use email OTP on every new owner login.
- Independent throttles for login, OTP send/verify, guest tracking, and order creation.
- Secure HTTP-only sessions, CSRF protection, strict CORS, session rotation/revocation, and fresh reauthentication for sensitive actions.
- Private validated uploads with generated filenames.
- Audit sensitive events without logging passwords, OTPs, tokens, or file contents.
- Explicit Pydantic response schemas and least-data API responses.

## Required task report

- **Done:** completed work.
- **Files:** important files changed.
- **Verification:** exact checks and results.
- **Next:** one logical next task or blocker.

