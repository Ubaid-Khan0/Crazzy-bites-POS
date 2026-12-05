from fastapi import APIRouter

from app.api.v1.cart import router as cart_router
from app.api.v1.checkout import router as checkout_router
from app.api.v1.health import router as health_router
from app.api.v1.menu import router as menu_router
from app.api.v1.owner_auth import router as owner_auth_router
from app.api.v1.owner_menu import router as owner_menu_router
from app.api.v1.owner_operations import router as owner_operations_router
from app.api.v1.owner_orders import router as owner_orders_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(owner_auth_router)
api_router.include_router(menu_router)
api_router.include_router(cart_router)
api_router.include_router(checkout_router)
api_router.include_router(owner_orders_router)
api_router.include_router(owner_menu_router)
api_router.include_router(owner_operations_router)
