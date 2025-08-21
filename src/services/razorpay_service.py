"""
Razorpay Service
High-level wrapper for Razorpay payment operations via MCP tools
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger()


class RazorpayService:
    """Service for managing Razorpay payments through MCP"""
    
    def __init__(self, mcp_client=None):
        """Initialize Razorpay service
        
        Args:
            mcp_client: MCP client instance with Razorpay server connection
        """
        self.mcp_client = mcp_client
        self.currency = "INR"  # Default currency
        
    async def create_payment_link_for_order(
        self,
        order_id: str,
        amount: float,
        customer_details: Dict[str, str],
        description: str = None,
        notes: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """Create a payment link for an order
        
        Args:
            order_id: Unique order ID
            amount: Amount in rupees
            customer_details: Dictionary with name, email, contact
            description: Payment description
            notes: Additional notes
            
        Returns:
            Dictionary with payment link details
        """
        try:
            # Convert amount to paise (smallest currency unit)
            amount_in_paise = int(amount * 100)
            
            # Prepare payment link parameters
            payment_link_params = {
                "amount": amount_in_paise,
                "currency": self.currency,
                "description": description or f"Payment for Order {order_id}",
                "customer": {
                    "name": customer_details.get("name", ""),
                    "email": customer_details.get("email", ""),
                    "contact": customer_details.get("contact", "")
                },
                "callback_url": os.getenv("RAZORPAY_CALLBACK_URL", ""),
                "callback_method": "get",
                "reminder_enable": True,
                "notes": notes or {"order_id": order_id}
            }
            
            logger.info(f"Creating payment link for order {order_id}, amount: ₹{amount}")
            
            # Call Razorpay MCP tool
            if self.mcp_client and hasattr(self.mcp_client, 'server_manager'):
                result = await self.mcp_client.server_manager.call_tool(
                    "create_payment_link",
                    payment_link_params
                )
                
                logger.info(f"Payment link created successfully: {result}")
                
                # Parse result and extract payment link details
                if isinstance(result, dict) and result.get("success", False):
                    return {
                        "success": True,
                        "payment_link_id": result.get("id"),
                        "payment_link_url": result.get("short_url"),
                        "amount": amount,
                        "currency": self.currency,
                        "status": result.get("status", "created"),
                        "created_at": result.get("created_at"),
                        "order_id": order_id
                    }
                else:
                    return {
                        "success": False,
                        "error": result.get("error", "Failed to create payment link")
                    }
            else:
                logger.error("MCP client not available or Razorpay server not connected")
                return {
                    "success": False,
                    "error": "Payment service not available"
                }
                
        except Exception as e:
            logger.error(f"Error creating payment link: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def check_payment_status(self, payment_link_id: str) -> Dict[str, Any]:
        """Check the status of a payment link
        
        Args:
            payment_link_id: Razorpay payment link ID
            
        Returns:
            Dictionary with payment status details
        """
        try:
            logger.info(f"Checking payment status for link: {payment_link_id}")
            
            if self.mcp_client and hasattr(self.mcp_client, 'server_manager'):
                result = await self.mcp_client.server_manager.call_tool(
                    "fetch_payment_link",
                    {"payment_link_id": payment_link_id}
                )
                
                if isinstance(result, dict):
                    return {
                        "success": True,
                        "payment_link_id": payment_link_id,
                        "status": result.get("status"),
                        "amount_paid": result.get("amount_paid", 0) / 100,  # Convert from paise
                        "amount": result.get("amount", 0) / 100,
                        "payments": result.get("payments", []),
                        "updated_at": result.get("updated_at")
                    }
                else:
                    return {
                        "success": False,
                        "error": "Invalid response from payment service"
                    }
            else:
                return {
                    "success": False,
                    "error": "Payment service not available"
                }
                
        except Exception as e:
            logger.error(f"Error checking payment status: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def fetch_payment_details(self, payment_id: str) -> Dict[str, Any]:
        """Fetch detailed information about a specific payment
        
        Args:
            payment_id: Razorpay payment ID
            
        Returns:
            Dictionary with payment details
        """
        try:
            logger.info(f"Fetching payment details for: {payment_id}")
            
            if self.mcp_client and hasattr(self.mcp_client, 'server_manager'):
                result = await self.mcp_client.server_manager.call_tool(
                    "fetch_payment",
                    {"payment_id": payment_id}
                )
                
                if isinstance(result, dict):
                    return {
                        "success": True,
                        "payment_id": payment_id,
                        "amount": result.get("amount", 0) / 100,  # Convert from paise
                        "currency": result.get("currency"),
                        "status": result.get("status"),
                        "method": result.get("method"),
                        "captured": result.get("captured"),
                        "card": result.get("card"),
                        "bank": result.get("bank"),
                        "wallet": result.get("wallet"),
                        "vpa": result.get("vpa"),
                        "email": result.get("email"),
                        "contact": result.get("contact"),
                        "notes": result.get("notes", {}),
                        "created_at": result.get("created_at")
                    }
                else:
                    return {
                        "success": False,
                        "error": "Invalid response from payment service"
                    }
            else:
                return {
                    "success": False,
                    "error": "Payment service not available"
                }
                
        except Exception as e:
            logger.error(f"Error fetching payment details: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_refund(
        self,
        payment_id: str,
        amount: Optional[float] = None,
        notes: Optional[Dict[str, str]] = None,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a refund for a payment
        
        Args:
            payment_id: Razorpay payment ID
            amount: Refund amount in rupees (full refund if None)
            notes: Additional notes
            reason: Reason for refund
            
        Returns:
            Dictionary with refund details
        """
        try:
            logger.info(f"Creating refund for payment: {payment_id}")
            
            refund_params = {
                "payment_id": payment_id
            }
            
            if amount is not None:
                refund_params["amount"] = int(amount * 100)  # Convert to paise
                
            if notes:
                refund_params["notes"] = notes
                
            if reason:
                if "notes" not in refund_params:
                    refund_params["notes"] = {}
                refund_params["notes"]["reason"] = reason
            
            if self.mcp_client and hasattr(self.mcp_client, 'server_manager'):
                result = await self.mcp_client.server_manager.call_tool(
                    "create_refund",
                    refund_params
                )
                
                if isinstance(result, dict) and result.get("id"):
                    return {
                        "success": True,
                        "refund_id": result.get("id"),
                        "payment_id": payment_id,
                        "amount": result.get("amount", 0) / 100,  # Convert from paise
                        "currency": result.get("currency"),
                        "status": result.get("status"),
                        "created_at": result.get("created_at"),
                        "notes": result.get("notes", {})
                    }
                else:
                    return {
                        "success": False,
                        "error": result.get("error", "Failed to create refund")
                    }
            else:
                return {
                    "success": False,
                    "error": "Payment service not available"
                }
                
        except Exception as e:
            logger.error(f"Error creating refund: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def resend_payment_link(
        self,
        payment_link_id: str,
        medium: str = "sms"
    ) -> Dict[str, Any]:
        """Resend payment link notification
        
        Args:
            payment_link_id: Razorpay payment link ID
            medium: Notification medium ('sms' or 'email')
            
        Returns:
            Dictionary with operation status
        """
        try:
            logger.info(f"Resending payment link {payment_link_id} via {medium}")
            
            if self.mcp_client and hasattr(self.mcp_client, 'server_manager'):
                result = await self.mcp_client.server_manager.call_tool(
                    "send_payment_link",
                    {
                        "payment_link_id": payment_link_id,
                        "medium": medium
                    }
                )
                
                if isinstance(result, dict) and result.get("success", False):
                    return {
                        "success": True,
                        "message": f"Payment link sent via {medium}"
                    }
                else:
                    return {
                        "success": False,
                        "error": result.get("error", "Failed to send payment link")
                    }
            else:
                return {
                    "success": False,
                    "error": "Payment service not available"
                }
                
        except Exception as e:
            logger.error(f"Error resending payment link: {e}")
            return {
                "success": False,
                "error": str(e)
            }