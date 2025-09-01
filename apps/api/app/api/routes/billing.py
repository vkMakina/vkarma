"""
Billing routes for Stripe integration
"""
import logging
from typing import Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.services.billing import BillingService
from app.schemas import BillingResponse, SubscriptionCreate, SubscriptionUpdate

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/customers")
async def create_customer(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create Stripe customer for organization"""
    try:
        billing_service = BillingService(db)
        
        customer_id = await billing_service.create_customer(
            organization_id=str(current_user.organization_id),
            email=current_user.email,
            name=current_user.name
        )
        
        return {"customer_id": customer_id}
        
    except Exception as e:
        logger.error(f"Customer creation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Customer creation failed: {str(e)}")


@router.post("/subscriptions")
async def create_subscription(
    subscription_data: SubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new subscription"""
    try:
        billing_service = BillingService(db)
        
        # Get organization billing info
        billing_info = await billing_service.get_organization_billing_info(
            str(current_user.organization_id)
        )
        
        if not billing_info.get('customer_id'):
            raise HTTPException(status_code=400, detail="No Stripe customer found")
        
        subscription = await billing_service.create_subscription(
            customer_id=billing_info['customer_id'],
            price_id=subscription_data.price_id,
            trial_days=subscription_data.trial_days
        )
        
        return subscription
        
    except Exception as e:
        logger.error(f"Subscription creation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Subscription creation failed: {str(e)}")


@router.put("/subscriptions/{subscription_id}")
async def update_subscription(
    subscription_id: str,
    subscription_data: SubscriptionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update an existing subscription"""
    try:
        billing_service = BillingService(db)
        
        subscription = await billing_service.update_subscription(
            subscription_id=subscription_id,
            price_id=subscription_data.price_id,
            prorate=subscription_data.prorate
        )
        
        return subscription
        
    except Exception as e:
        logger.error(f"Subscription update failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Subscription update failed: {str(e)}")


@router.delete("/subscriptions/{subscription_id}")
async def cancel_subscription(
    subscription_id: str,
    at_period_end: bool = True,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Cancel a subscription"""
    try:
        billing_service = BillingService(db)
        
        result = await billing_service.cancel_subscription(
            subscription_id=subscription_id,
            at_period_end=at_period_end
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Subscription cancellation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Subscription cancellation failed: {str(e)}")


@router.get("/subscriptions")
async def get_subscriptions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get organization subscriptions"""
    try:
        billing_service = BillingService(db)
        
        billing_info = await billing_service.get_organization_billing_info(
            str(current_user.organization_id)
        )
        
        if not billing_info.get('customer_id'):
            return {"subscriptions": []}
        
        subscriptions = await billing_service.get_customer_subscriptions(
            billing_info['customer_id']
        )
        
        return {"subscriptions": subscriptions}
        
    except Exception as e:
        logger.error(f"Subscriptions retrieval failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Subscriptions retrieval failed: {str(e)}")


@router.get("/billing-info")
async def get_billing_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get organization billing information"""
    try:
        billing_service = BillingService(db)
        
        billing_info = await billing_service.get_organization_billing_info(
            str(current_user.organization_id)
        )
        
        return billing_info
        
    except Exception as e:
        logger.error(f"Billing info retrieval failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Billing info retrieval failed: {str(e)}")


@router.get("/upcoming-invoice")
async def get_upcoming_invoice(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get upcoming invoice"""
    try:
        billing_service = BillingService(db)
        
        billing_info = await billing_service.get_organization_billing_info(
            str(current_user.organization_id)
        )
        
        if not billing_info.get('customer_id'):
            return {"invoice": None}
        
        invoice = await billing_service.get_upcoming_invoice(
            billing_info['customer_id']
        )
        
        return {"invoice": invoice}
        
    except Exception as e:
        logger.error(f"Invoice retrieval failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Invoice retrieval failed: {str(e)}")


@router.post("/portal-session")
async def create_portal_session(
    return_url: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create billing portal session"""
    try:
        billing_service = BillingService(db)
        
        billing_info = await billing_service.get_organization_billing_info(
            str(current_user.organization_id)
        )
        
        if not billing_info.get('customer_id'):
            raise HTTPException(status_code=400, detail="No Stripe customer found")
        
        portal_url = await billing_service.create_billing_portal_session(
            customer_id=billing_info['customer_id'],
            return_url=return_url
        )
        
        return {"url": portal_url}
        
    except Exception as e:
        logger.error(f"Portal session creation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Portal session creation failed: {str(e)}")


@router.post("/checkout-session")
async def create_checkout_session(
    price_id: str,
    success_url: str,
    cancel_url: str,
    trial_days: int = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create Stripe Checkout session"""
    try:
        billing_service = BillingService(db)
        
        billing_info = await billing_service.get_organization_billing_info(
            str(current_user.organization_id)
        )
        
        if not billing_info.get('customer_id'):
            # Create customer first
            customer_id = await billing_service.create_customer(
                organization_id=str(current_user.organization_id),
                email=current_user.email,
                name=current_user.name
            )
        else:
            customer_id = billing_info['customer_id']
        
        checkout_url = await billing_service.create_checkout_session(
            customer_id=customer_id,
            price_id=price_id,
            success_url=success_url,
            cancel_url=cancel_url,
            trial_days=trial_days
        )
        
        return {"url": checkout_url}
        
    except Exception as e:
        logger.error(f"Checkout session creation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Checkout session creation failed: {str(e)}")


@router.post("/usage")
async def record_usage(
    subscription_item_id: str,
    quantity: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Record usage for metered billing"""
    try:
        billing_service = BillingService(db)
        
        usage_record = await billing_service.create_usage_record(
            subscription_item_id=subscription_item_id,
            quantity=quantity
        )
        
        return usage_record
        
    except Exception as e:
        logger.error(f"Usage recording failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage recording failed: {str(e)}")


@router.post("/webhooks")
async def handle_webhook(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Handle Stripe webhooks"""
    try:
        payload = await request.body()
        signature = request.headers.get('stripe-signature')
        
        if not signature:
            raise HTTPException(status_code=400, detail="Missing Stripe signature")
        
        billing_service = BillingService(db)
        result = await billing_service.handle_webhook(payload, signature)
        
        return result
        
    except Exception as e:
        logger.error(f"Webhook handling failed: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Webhook handling failed: {str(e)}")


@router.get("/plans")
async def get_available_plans():
    """Get available subscription plans"""
    # This should be configured based on your actual plans
    plans = [
        {
            "id": "free",
            "name": "Free",
            "description": "Perfect for getting started",
            "price": 0,
            "billing_period": "month",
            "features": [
                "Up to 100 slides per month",
                "Basic templates",
                "PDF export",
                "Email support"
            ],
            "limits": {
                "slides_per_month": 100,
                "exports_per_month": 20,
                "storage_mb": 500,
                "collaborators": 3
            }
        },
        {
            "id": "pro",
            "name": "Pro",
            "description": "For growing teams and businesses",
            "price": 29,
            "billing_period": "month",
            "stripe_price_id": "price_pro_monthly",
            "features": [
                "Unlimited slides",
                "Premium templates",
                "All export formats",
                "Real-time collaboration",
                "Priority support"
            ],
            "limits": {
                "slides_per_month": -1,  # unlimited
                "exports_per_month": -1,
                "storage_mb": 50000,  # 50GB
                "collaborators": 25
            }
        },
        {
            "id": "enterprise",
            "name": "Enterprise",
            "description": "For large organizations",
            "price": 99,
            "billing_period": "month",
            "stripe_price_id": "price_enterprise_monthly",
            "features": [
                "Everything in Pro",
                "Custom templates",
                "SSO integration",
                "Advanced analytics",
                "Dedicated support"
            ],
            "limits": {
                "slides_per_month": -1,
                "exports_per_month": -1,
                "storage_mb": -1,  # unlimited
                "collaborators": -1
            }
        }
    ]
    
    return {"plans": plans}