"""
Monitor and analyze follow-up system performance
Provides insights into message delivery, user engagement, and system health
"""
import asyncio
import os
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from tabulate import tabulate
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv()


class FollowUpMonitor:
    """Monitor for follow-up system metrics and health"""
    
    def __init__(self):
        self.mongo_uri = os.getenv("MONGODB_URI")
        self.db_name = os.getenv("DB_NAME", "Core_db")  # Updated to Core_db
        self.client = None
        self.db = None
        self.collection = None
        
    async def connect(self):
        """Connect to MongoDB"""
        self.client = AsyncIOMotorClient(self.mongo_uri)
        self.db = self.client[self.db_name]
        self.collection = self.db["followup_events"]
        
    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            
    async def get_system_overview(self) -> Dict[str, Any]:
        """Get overall system statistics"""
        # Total events
        total_events = await self.collection.count_documents({})
        
        # Active events
        active_events = await self.collection.count_documents({"status": "active"})
        
        # Completed events
        completed_events = await self.collection.count_documents({"status": "completed"})
        
        # Cancelled events
        cancelled_events = await self.collection.count_documents({"status": "cancelled"})
        
        # Due events
        due_events = await self.collection.count_documents({
            "status": "active",
            "next_message_due": {"$lte": datetime.now(timezone.utc)}
        })
        
        # Events by type
        cart_events = await self.collection.count_documents({"event_type": "cart_item_added"})
        order_events = await self.collection.count_documents({"event_type": "order_placed"})
        
        return {
            "total_events": total_events,
            "active_events": active_events,
            "completed_events": completed_events,
            "cancelled_events": cancelled_events,
            "due_events": due_events,
            "cart_abandonment_events": cart_events,
            "order_review_events": order_events,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    async def get_message_statistics(self) -> Dict[str, Any]:
        """Get message delivery statistics"""
        # Get all events with messages sent
        pipeline = [
            {"$match": {"messages_sent": {"$exists": True, "$ne": []}}},
            {"$project": {
                "event_type": 1,
                "messages_count": {"$size": "$messages_sent"},
                "messages_sent": 1
            }}
        ]
        
        cursor = self.collection.aggregate(pipeline)
        events_with_messages = await cursor.to_list(length=None)
        
        # Calculate statistics
        total_messages_sent = sum(event["messages_count"] for event in events_with_messages)
        
        # Messages sent today
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        messages_today = 0
        
        for event in events_with_messages:
            for message in event.get("messages_sent", []):
                if message.get("sent_at") and message["sent_at"] >= today_start:
                    messages_today += 1
                    
        # Messages by template
        template_counts = {}
        for event in events_with_messages:
            for message in event.get("messages_sent", []):
                template = message.get("template", "unknown")
                template_counts[template] = template_counts.get(template, 0) + 1
                
        return {
            "total_messages_sent": total_messages_sent,
            "messages_sent_today": messages_today,
            "average_messages_per_event": round(total_messages_sent / len(events_with_messages), 2) if events_with_messages else 0,
            "template_distribution": template_counts
        }
        
    async def get_conversion_metrics(self) -> Dict[str, Any]:
        """Get conversion and engagement metrics"""
        # Cart recovery rate
        cart_events_total = await self.collection.count_documents({"event_type": "cart_item_added"})
        cart_events_purchased = await self.collection.count_documents({
            "event_type": "cart_item_added",
            "completion_reason": "user_purchased"
        })
        
        cart_recovery_rate = 0
        if cart_events_total > 0:
            cart_recovery_rate = round((cart_events_purchased / cart_events_total) * 100, 2)
            
        # Review submission rate
        order_events_total = await self.collection.count_documents({"event_type": "order_placed"})
        order_events_reviewed = await self.collection.count_documents({
            "event_type": "order_placed",
            "completion_reason": "review_submitted"
        })
        
        review_submission_rate = 0
        if order_events_total > 0:
            review_submission_rate = round((order_events_reviewed / order_events_total) * 100, 2)
            
        # Opt-out rate
        total_users = await self.collection.distinct("user_phone")
        opted_out_events = await self.collection.count_documents({
            "completion_reason": "user_opted_out"
        })
        
        opt_out_rate = 0
        if len(total_users) > 0:
            opt_out_rate = round((opted_out_events / len(total_users)) * 100, 2)
            
        return {
            "cart_recovery_rate": f"{cart_recovery_rate}%",
            "review_submission_rate": f"{review_submission_rate}%",
            "opt_out_rate": f"{opt_out_rate}%",
            "total_unique_users": len(total_users),
            "recovered_purchases": cart_events_purchased,
            "submitted_reviews": order_events_reviewed
        }
        
    async def get_upcoming_messages(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get upcoming scheduled messages"""
        # Find active events with future messages
        cursor = self.collection.find({
            "status": "active",
            "next_message_due": {"$gte": datetime.now(timezone.utc)}
        }).sort("next_message_due", 1).limit(limit)
        
        events = await cursor.to_list(length=limit)
        
        upcoming = []
        for event in events:
            messages_sent = len(event.get("messages_sent", []))
            schedule = event.get("followup_config", {}).get("schedule", [])
            
            if messages_sent < len(schedule):
                next_template = schedule[messages_sent].get("template", "unknown")
                
                upcoming.append({
                    "user_phone": event["user_phone"][-4:],  # Last 4 digits for privacy
                    "event_type": event["event_type"],
                    "next_message_template": next_template,
                    "scheduled_time": event["next_message_due"].strftime("%Y-%m-%d %H:%M UTC"),
                    "time_until": str(event["next_message_due"] - datetime.now(timezone.utc)).split('.')[0]
                })
                
        return upcoming
        
    async def get_overdue_messages(self) -> List[Dict[str, Any]]:
        """Get overdue messages that need immediate attention"""
        # Find overdue active events
        cursor = self.collection.find({
            "status": "active",
            "next_message_due": {"$lt": datetime.now(timezone.utc)}
        }).sort("next_message_due", 1)
        
        events = await cursor.to_list(length=None)
        
        overdue = []
        for event in events:
            time_overdue = datetime.now(timezone.utc) - event["next_message_due"]
            
            overdue.append({
                "event_id": event["event_id"],
                "user_phone": event["user_phone"][-4:],  # Last 4 digits for privacy
                "event_type": event["event_type"],
                "overdue_by": str(time_overdue).split('.')[0],
                "messages_sent": len(event.get("messages_sent", []))
            })
            
        return overdue
        
    async def get_user_engagement_summary(self) -> Dict[str, Any]:
        """Get user engagement summary"""
        # Get all users and their event counts
        pipeline = [
            {"$group": {
                "_id": "$user_phone",
                "total_events": {"$sum": 1},
                "active_events": {
                    "$sum": {"$cond": [{"$eq": ["$status", "active"]}, 1, 0]}
                },
                "completed_events": {
                    "$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}
                },
                "cart_events": {
                    "$sum": {"$cond": [{"$eq": ["$event_type", "cart_item_added"]}, 1, 0]}
                },
                "order_events": {
                    "$sum": {"$cond": [{"$eq": ["$event_type", "order_placed"]}, 1, 0]}
                }
            }},
            {"$sort": {"total_events": -1}},
            {"$limit": 10}
        ]
        
        cursor = self.collection.aggregate(pipeline)
        top_users = await cursor.to_list(length=10)
        
        # Format for display
        user_summary = []
        for user in top_users:
            user_summary.append({
                "user": user["_id"][-4:],  # Last 4 digits
                "total_events": user["total_events"],
                "active": user["active_events"],
                "completed": user["completed_events"],
                "carts": user["cart_events"],
                "orders": user["order_events"]
            })
            
        return user_summary
        
    async def generate_report(self):
        """Generate comprehensive monitoring report"""
        print("\n" + "="*80)
        print("FOLLOW-UP SYSTEM MONITORING REPORT")
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        
        # System Overview
        print("\n📊 SYSTEM OVERVIEW")
        overview = await self.get_system_overview()
        overview_table = [
            ["Total Events", overview["total_events"]],
            ["Active Events", overview["active_events"]],
            ["Completed Events", overview["completed_events"]],
            ["Cancelled Events", overview["cancelled_events"]],
            ["Due for Processing", overview["due_events"]],
            ["Cart Abandonment Events", overview["cart_abandonment_events"]],
            ["Order Review Events", overview["order_review_events"]]
        ]
        print(tabulate(overview_table, headers=["Metric", "Value"], tablefmt="grid"))
        
        # Message Statistics
        print("\n📨 MESSAGE STATISTICS")
        msg_stats = await self.get_message_statistics()
        msg_table = [
            ["Total Messages Sent", msg_stats["total_messages_sent"]],
            ["Messages Sent Today", msg_stats["messages_sent_today"]],
            ["Avg Messages/Event", msg_stats["average_messages_per_event"]]
        ]
        print(tabulate(msg_table, headers=["Metric", "Value"], tablefmt="grid"))
        
        if msg_stats["template_distribution"]:
            print("\nTemplate Distribution:")
            template_table = [[template, count] for template, count in msg_stats["template_distribution"].items()]
            print(tabulate(template_table, headers=["Template", "Count"], tablefmt="grid"))
        
        # Conversion Metrics
        print("\n💰 CONVERSION METRICS")
        conversion = await self.get_conversion_metrics()
        conversion_table = [
            ["Cart Recovery Rate", conversion["cart_recovery_rate"]],
            ["Review Submission Rate", conversion["review_submission_rate"]],
            ["Opt-out Rate", conversion["opt_out_rate"]],
            ["Unique Users", conversion["total_unique_users"]],
            ["Recovered Purchases", conversion["recovered_purchases"]],
            ["Submitted Reviews", conversion["submitted_reviews"]]
        ]
        print(tabulate(conversion_table, headers=["Metric", "Value"], tablefmt="grid"))
        
        # Overdue Messages
        print("\n⚠️  OVERDUE MESSAGES")
        overdue = await self.get_overdue_messages()
        if overdue:
            print(tabulate(overdue[:5], headers="keys", tablefmt="grid"))
            if len(overdue) > 5:
                print(f"... and {len(overdue) - 5} more overdue messages")
        else:
            print("✅ No overdue messages")
        
        # Upcoming Messages
        print("\n📅 UPCOMING MESSAGES (Next 10)")
        upcoming = await self.get_upcoming_messages(10)
        if upcoming:
            print(tabulate(upcoming, headers="keys", tablefmt="grid"))
        else:
            print("No upcoming messages scheduled")
        
        # User Engagement
        print("\n👥 TOP USERS BY ENGAGEMENT")
        users = await self.get_user_engagement_summary()
        if users:
            print(tabulate(users, headers="keys", tablefmt="grid"))
        
        print("\n" + "="*80)
        print("Report generation complete")
        

async def main():
    """Main monitoring function"""
    monitor = FollowUpMonitor()
    
    try:
        await monitor.connect()
        await monitor.generate_report()
        
        # Optional: Export to JSON
        if "--export" in sys.argv:
            export_data = {
                "overview": await monitor.get_system_overview(),
                "messages": await monitor.get_message_statistics(),
                "conversion": await monitor.get_conversion_metrics(),
                "overdue": await monitor.get_overdue_messages(),
                "upcoming": await monitor.get_upcoming_messages(20)
            }
            
            filename = f"followup_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            print(f"\nReport exported to: {filename}")
            
    finally:
        await monitor.disconnect()


if __name__ == "__main__":
    print("Follow-Up System Monitor")
    print("Usage: python monitor_followup_system.py [--export]")
    asyncio.run(main())