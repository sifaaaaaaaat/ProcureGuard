@'
# ProcureGuard

**Procurement and Accounts Payable Management System**

ProcureGuard is a Python-based procurement management backend designed to manage suppliers, purchase orders, goods receipts, supplier invoices, invoice matching, exceptions, and approval workflows.

## Core Features

- **Supplier Management:** Create and manage supplier records.
- **Purchase Order Management:** Create purchase orders and manage order lines.
- **Goods Receipt Management:** Record deliveries, inspect goods, and track accepted and rejected quantities.
- **Invoice Management:** Register supplier invoices and calculate invoice totals.
- **Three-Way Matching:** Compare purchase orders, accepted goods receipts, and supplier invoices.
- **Exception Management:** Detect, track, resolve, and reopen invoice discrepancies.
- **Approval Policies:** Configure financial approval thresholds and required roles.
- **Approval Workflow:** Create approval requests, manage pending approvals, and record approval or rejection decisions.

## Technology Stack

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic
- Alembic
- Pytest
- PyJWT
- Argon2

## Project Structure

```text
ProcureGuard/
├── alembic/
│   └── versions/
├── app/
│   ├── api/routes/
│   ├── core/
│   ├── db/
│   ├── models/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md