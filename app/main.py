from fastapi import FastAPI

from app.core.config import settings

# Register all SQLAlchemy models.
import app.models.registry

from app.api.routes import suppliers
from app.api.routes import purchase_orders
from app.api.routes import goods_receipts
from app.api.routes import invoices
from app.api.routes.auth import router as auth_router
from app.api.routes.invoice_exceptions import router as invoice_exceptions_router
from app.api.routes.approvals import router as approvals_router
from app.api.routes.approval_policies import (
    router as approval_policies_router,
)






app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
)


app.include_router(
    suppliers.router,
    prefix="/api/v1",
)

app.include_router(
    purchase_orders.router,
    prefix="/api/v1",
)

app.include_router(
    goods_receipts.router,
    prefix="/api/v1",
)

app.include_router(
    invoices.router,
    prefix="/api/v1",
)
app.include_router(
    auth_router, 
    prefix="/api/v1",
)
app.include_router(
    invoice_exceptions_router, 
    prefix="/api/v1",
)
app.include_router(approvals_router, 
                   prefix="/api/v1",
)
app.include_router(
    approval_policies_router,
    prefix="/api/v1",
)



@app.get("/")
def root():
    return {
        "message": "Welcome to ProcureGuard API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
    }