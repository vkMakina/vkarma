"""
Stripe billing service for subscription and usage-based billing
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

import stripe
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError, VKarmaException
from app.models import Organization, User

logger = logging.getLogger(__name__)
settings = get_settings()

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


class BillingService:
    """Service for managing subscriptions and billing with Stripe"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        
        if not settings.STRIPE_SECRET_KEY:
            logger.warning("Stripe not configured - billing features disabled")
    
    async def create_customer(self, organization_id: str, email: str, name: str) -> str:
        """Create a Stripe customer for an organization"""
        try:
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata={
                    'organization_id': organization_id
                }
            )
            
            # Update organization with Stripe customer ID
            await self.db.execute(
                update(Organization)
                .where(Organization.id == organization_id)
                .values(billing_id=customer.id)
            )
            await self.db.commit()
            
            logger.info(f"Created Stripe customer {customer.id} for organization {organization_id}")
            return customer.id
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe customer creation failed: {e}")
            raise ExternalServiceError("Stripe", f"Customer creation failed: {str(e)}")
    
    async def create_subscription(
        self, 
        customer_id: str, 
        price_id: str,
        trial_days: Optional[int] = None
    ) -> Dict[str, Any]:
        """Create a subscription for a customer"""
        try:
            subscription_data = {
                'customer': customer_id,
                'items': [{'price': price_id}],
                'payment_behavior': 'default_incomplete',
                'payment_settings': {'save_default_payment_method': 'on_subscription'},
                'expand': ['latest_invoice.payment_intent'],
            }
            
            if trial_days:
                subscription_data['trial_period_days'] = trial_days
            
            subscription = stripe.Subscription.create(**subscription_data)
            
            return {
                'subscription_id': subscription.id,
                'client_secret': subscription.latest_invoice.payment_intent.client_secret,
                'status': subscription.status
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription creation failed: {e}")
            raise ExternalServiceError("Stripe", f"Subscription creation failed: {str(e)}")
    
    async def update_subscription(
        self, 
        subscription_id: str, 
        price_id: str,
        prorate: bool = True
    ) -> Dict[str, Any]:
        """Update an existing subscription"""
        try:
            subscription = stripe.Subscription.retrieve(subscription_id)
            
            stripe.Subscription.modify(
                subscription_id,
                items=[{
                    'id': subscription['items']['data'][0].id,
                    'price': price_id,
                }],
                proration_behavior='create_prorations' if prorate else 'none'
            )
            
            updated_subscription = stripe.Subscription.retrieve(subscription_id)
            
            return {
                'subscription_id': updated_subscription.id,
                'status': updated_subscription.status,
                'current_period_end': updated_subscription.current_period_end
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription update failed: {e}")
            raise ExternalServiceError("Stripe", f"Subscription update failed: {str(e)}")
    
    async def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> Dict[str, Any]:
        """Cancel a subscription"""
        try:
            if at_period_end:
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
            else:
                subscription = stripe.Subscription.delete(subscription_id)
            
            return {
                'subscription_id': subscription.id,
                'status': subscription.status,
                'canceled_at': subscription.canceled_at,
                'cancel_at_period_end': subscription.cancel_at_period_end
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription cancellation failed: {e}")
            raise ExternalServiceError("Stripe", f"Subscription cancellation failed: {str(e)}")
    
    async def create_usage_record(
        self, 
        subscription_item_id: str, 
        quantity: int,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a usage record for metered billing"""
        try:
            usage_record = stripe.UsageRecord.create(
                subscription_item=subscription_item_id,
                quantity=quantity,
                timestamp=int(timestamp.timestamp()) if timestamp else None,
                action='increment'  # or 'set'
            )
            
            return {
                'usage_record_id': usage_record.id,
                'quantity': usage_record.quantity,
                'timestamp': usage_record.timestamp
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Usage record creation failed: {e}")
            raise ExternalServiceError("Stripe", f"Usage record creation failed: {str(e)}")
    
    async def get_subscription(self, subscription_id: str) -> Dict[str, Any]:
        """Get subscription details"""
        try:
            subscription = stripe.Subscription.retrieve(subscription_id)
            
            return {
                'id': subscription.id,
                'status': subscription.status,
                'current_period_start': subscription.current_period_start,
                'current_period_end': subscription.current_period_end,
                'cancel_at_period_end': subscription.cancel_at_period_end,
                'canceled_at': subscription.canceled_at,
                'trial_end': subscription.trial_end,
                'items': [
                    {
                        'id': item.id,
                        'price_id': item.price.id,
                        'quantity': item.quantity
                    }
                    for item in subscription.items.data
                ]
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Subscription retrieval failed: {e}")
            raise ExternalServiceError("Stripe", f"Subscription retrieval failed: {str(e)}")
    
    async def get_customer_subscriptions(self, customer_id: str) -> List[Dict[str, Any]]:
        """Get all subscriptions for a customer"""
        try:
            subscriptions = stripe.Subscription.list(customer=customer_id)
            
            return [
                {
                    'id': sub.id,
                    'status': sub.status,
                    'current_period_start': sub.current_period_start,
                    'current_period_end': sub.current_period_end,
                    'cancel_at_period_end': sub.cancel_at_period_end,
                    'items': [
                        {
                            'id': item.id,
                            'price_id': item.price.id,
                            'quantity': item.quantity
                        }
                        for item in sub.items.data
                    ]
                }
                for sub in subscriptions.data
            ]
            
        except stripe.error.StripeError as e:
            logger.error(f"Customer subscriptions retrieval failed: {e}")
            raise ExternalServiceError("Stripe", f"Subscriptions retrieval failed: {str(e)}")
    
    async def get_upcoming_invoice(self, customer_id: str) -> Dict[str, Any]:
        """Get the upcoming invoice for a customer"""
        try:
            invoice = stripe.Invoice.upcoming(customer=customer_id)
            
            return {
                'amount_due': invoice.amount_due,
                'currency': invoice.currency,
                'period_start': invoice.period_start,
                'period_end': invoice.period_end,
                'subscription_id': invoice.subscription,
                'lines': [
                    {
                        'description': line.description,
                        'amount': line.amount,
                        'quantity': line.quantity,
                        'price_id': line.price.id if line.price else None
                    }
                    for line in invoice.lines.data
                ]
            }
            
        except stripe.error.StripeError as e:
            if e.code == 'invoice_upcoming_none':
                return None
            logger.error(f"Upcoming invoice retrieval failed: {e}")
            raise ExternalServiceError("Stripe", f"Invoice retrieval failed: {str(e)}")
    
    async def create_billing_portal_session(
        self, 
        customer_id: str, 
        return_url: str
    ) -> str:
        """Create a billing portal session for customer self-service"""
        try:
            session = stripe.billing_portal.Session.create(
                customer=customer_id,
                return_url=return_url
            )
            
            return session.url
            
        except stripe.error.StripeError as e:
            logger.error(f"Billing portal session creation failed: {e}")
            raise ExternalServiceError("Stripe", f"Portal session creation failed: {str(e)}")
    
    async def create_checkout_session(
        self,
        customer_id: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
        trial_days: Optional[int] = None
    ) -> str:
        """Create a Stripe Checkout session for subscription"""
        try:
            session_data = {
                'customer': customer_id,
                'payment_method_types': ['card'],
                'line_items': [{
                    'price': price_id,
                    'quantity': 1,
                }],
                'mode': 'subscription',
                'success_url': success_url,
                'cancel_url': cancel_url,
            }
            
            if trial_days:
                session_data['subscription_data'] = {
                    'trial_period_days': trial_days
                }
            
            session = stripe.checkout.Session.create(**session_data)
            
            return session.url
            
        except stripe.error.StripeError as e:
            logger.error(f"Checkout session creation failed: {e}")
            raise ExternalServiceError("Stripe", f"Checkout session creation failed: {str(e)}")
    
    async def handle_webhook(self, payload: bytes, signature: str) -> Dict[str, Any]:
        """Handle Stripe webhook events"""
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, settings.STRIPE_WEBHOOK_SECRET
            )
            
            event_type = event['type']
            data = event['data']['object']
            
            if event_type == 'customer.subscription.created':
                await self._handle_subscription_created(data)
            elif event_type == 'customer.subscription.updated':
                await self._handle_subscription_updated(data)
            elif event_type == 'customer.subscription.deleted':
                await self._handle_subscription_deleted(data)
            elif event_type == 'invoice.payment_succeeded':
                await self._handle_payment_succeeded(data)
            elif event_type == 'invoice.payment_failed':
                await self._handle_payment_failed(data)
            
            return {'status': 'processed', 'event_type': event_type}
            
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid webhook signature")
            raise VKarmaException("Invalid webhook signature", 400)
        except Exception as e:
            logger.error(f"Webhook processing failed: {e}", exc_info=True)
            raise VKarmaException(f"Webhook processing failed: {str(e)}", 500)
    
    async def _handle_subscription_created(self, subscription):
        """Handle subscription created event"""
        customer_id = subscription.get('customer')
        subscription_id = subscription.get('id')
        status = subscription.get('status')
        
        # Update organization with subscription info
        result = await self.db.execute(
            select(Organization).where(Organization.billing_id == customer_id)
        )
        organization = result.scalar_one_or_none()
        
        if organization:
            # Update organization plan based on subscription
            new_plan = self._get_plan_from_price_id(subscription['items']['data'][0]['price']['id'])
            
            await self.db.execute(
                update(Organization)
                .where(Organization.id == organization.id)
                .values(plan=new_plan)
            )
            await self.db.commit()
            
            logger.info(f"Updated organization {organization.id} plan to {new_plan}")
    
    async def _handle_subscription_updated(self, subscription):
        """Handle subscription updated event"""
        # Similar to created, but handle plan changes
        await self._handle_subscription_created(subscription)
    
    async def _handle_subscription_deleted(self, subscription):
        """Handle subscription deleted event"""
        customer_id = subscription.get('customer')
        
        # Downgrade organization to free plan
        result = await self.db.execute(
            select(Organization).where(Organization.billing_id == customer_id)
        )
        organization = result.scalar_one_or_none()
        
        if organization:
            await self.db.execute(
                update(Organization)
                .where(Organization.id == organization.id)
                .values(plan='free')
            )
            await self.db.commit()
            
            logger.info(f"Downgraded organization {organization.id} to free plan")
    
    async def _handle_payment_succeeded(self, invoice):
        """Handle successful payment"""
        logger.info(f"Payment succeeded for invoice {invoice['id']}")
        # Add logic for payment success notifications, etc.
    
    async def _handle_payment_failed(self, invoice):
        """Handle failed payment"""
        logger.warning(f"Payment failed for invoice {invoice['id']}")
        # Add logic for payment failure notifications, retry logic, etc.
    
    def _get_plan_from_price_id(self, price_id: str) -> str:
        """Map Stripe price ID to plan name"""
        # This should be configured based on your actual Stripe prices
        price_to_plan = {
            'price_pro_monthly': 'pro',
            'price_pro_yearly': 'pro',
            'price_enterprise_monthly': 'enterprise',
            'price_enterprise_yearly': 'enterprise'
        }
        
        return price_to_plan.get(price_id, 'free')
    
    async def get_organization_billing_info(self, organization_id: str) -> Dict[str, Any]:
        """Get billing information for an organization"""
        result = await self.db.execute(
            select(Organization).where(Organization.id == organization_id)
        )
        organization = result.scalar_one_or_none()
        
        if not organization or not organization.billing_id:
            return {'plan': 'free', 'status': 'no_subscription'}
        
        try:
            subscriptions = await self.get_customer_subscriptions(organization.billing_id)
            upcoming_invoice = await self.get_upcoming_invoice(organization.billing_id)
            
            active_subscription = None
            for sub in subscriptions:
                if sub['status'] in ['active', 'trialing']:
                    active_subscription = sub
                    break
            
            return {
                'plan': organization.plan,
                'customer_id': organization.billing_id,
                'subscription': active_subscription,
                'upcoming_invoice': upcoming_invoice,
                'status': active_subscription['status'] if active_subscription else 'inactive'
            }
            
        except Exception as e:
            logger.error(f"Failed to get billing info: {e}")
            return {'plan': organization.plan, 'status': 'error', 'error': str(e)}