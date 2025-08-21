"""
Monitor Data Flow Between MongoDB, Sessions, and Mem0
"""
import asyncio
import os
import json
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import redis.asyncio as redis
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

# Load environment variables
load_dotenv()

# Import models
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.models.database import User
from src.models.customer_profile import CustomerProfile
from src.core.session_manager import SessionManager
from src.services.mem0_mongodb_sync import get_sync_service

console = Console()


async def check_mongodb_data(phone_number: str):
    """Check MongoDB for user data"""
    console.print("\n[bold blue]MongoDB Data[/bold blue]")
    
    # Initialize MongoDB
    client = AsyncIOMotorClient(os.getenv("MONGODB_URI"))
    db_name = os.getenv("DB_NAME", "Onestep")
    database = client[db_name]
    
    await init_beanie(
        database=database,
        document_models=[User, CustomerProfile]
    )
    
    # Check user
    user = await User.find_one(User.phone_number == phone_number)
    if user:
        user_table = Table(title="User Data", box=box.ROUNDED)
        user_table.add_column("Field", style="cyan")
        user_table.add_column("Value", style="green")
        
        user_table.add_row("Name", user.name or "Not set")
        user_table.add_row("Email", user.email or "Not set")
        user_table.add_row("Location", user.personal_info.get("location", "Not set"))
        user_table.add_row("Total Orders", str(user.total_orders))
        user_table.add_row("Total Spent", f"₹{user.total_spent}")
        user_table.add_row("Last Active", user.last_active.strftime("%Y-%m-%d %H:%M:%S") if user.last_active else "Never")
        
        console.print(user_table)
    else:
        console.print("[yellow]No user found in MongoDB[/yellow]")
    
    # Check customer profile
    profile = await CustomerProfile.find_one(CustomerProfile.phone_number == phone_number)
    if profile:
        profile_table = Table(title="Customer Profile", box=box.ROUNDED)
        profile_table.add_column("Field", style="cyan")
        profile_table.add_column("Value", style="green")
        
        profile_table.add_row("Segments", ", ".join(profile.segments))
        profile_table.add_row("Loyalty Score", f"{profile.loyalty_score}/10")
        profile_table.add_row("Avg Order Value", f"₹{profile.average_order_value}")
        
        if profile.style_preferences:
            colors = profile.style_preferences.get("preferred_colors", [])
            profile_table.add_row("Preferred Colors", ", ".join(colors) if colors else "Not set")
            
            brands = profile.style_preferences.get("favorite_brands", [])
            profile_table.add_row("Favorite Brands", ", ".join(brands) if brands else "Not set")
        
        console.print(profile_table)
    else:
        console.print("[yellow]No customer profile found in MongoDB[/yellow]")
    
    client.close()
    return user, profile


async def check_session_data(phone_number: str):
    """Check Redis session data"""
    console.print("\n[bold blue]Session Data[/bold blue]")
    
    # Initialize Redis
    redis_client = await redis.from_url(
        f"redis://{os.getenv('REDIS_HOST', 'localhost')}:{os.getenv('REDIS_PORT', 6379)}"
    )
    
    session_manager = SessionManager(redis_client)
    
    # Get session
    key = f"session:{phone_number}"
    session_data = await redis_client.get(key)
    
    if session_data:
        session = json.loads(session_data)
        
        session_table = Table(title="Session State", box=box.ROUNDED)
        session_table.add_column("Field", style="cyan")
        session_table.add_column("Value", style="green")
        
        # User info from session
        user_info = session.get("user_data", {}).get("user_info", {})
        session_table.add_row("Name", user_info.get("name", "Not set"))
        session_table.add_row("Email", user_info.get("email", "Not set"))
        session_table.add_row("Location", user_info.get("location", "Not set"))
        
        # DB load status
        session_table.add_row("DB Data Loaded", "Yes" if session.get("db_data_loaded") else "No")
        if session.get("db_load_timestamp"):
            session_table.add_row("DB Load Time", session["db_load_timestamp"])
        
        # Segments
        segments = session.get("user_data", {}).get("user_segments", [])
        session_table.add_row("Segments", ", ".join(segments) if segments else "Not set")
        
        # Current state
        session_table.add_row("Conversation State", session.get("conversation_flow_state", "initial"))
        
        # Cart items
        cart_items = session.get("fashion", {}).get("cart_items", [])
        session_table.add_row("Cart Items", str(len(cart_items)))
        
        console.print(session_table)
        
        # Show if session has MongoDB data
        if session.get("db_data_loaded"):
            console.print("[green]✓ Session loaded data from MongoDB[/green]")
        else:
            console.print("[yellow]⚠ Session does not have MongoDB data[/yellow]")
    else:
        console.print("[yellow]No session found in Redis[/yellow]")
    
    await redis_client.close()
    return session_data is not None


async def check_mem0_memories(phone_number: str):
    """Check Mem0 memories"""
    console.print("\n[bold blue]Mem0 Memories[/bold blue]")
    
    try:
        sync_service = get_sync_service()
        memories = await sync_service._fetch_user_memories(phone_number)
        
        if memories:
            memory_table = Table(title="Recent Memories", box=box.ROUNDED)
            memory_table.add_column("#", style="cyan", width=3)
            memory_table.add_column("Memory", style="green")
            memory_table.add_column("Created", style="yellow")
            
            for i, memory in enumerate(memories[:10]):  # Show last 10
                text = memory.get("text", memory.get("memory", ""))
                created = memory.get("created_at", "Unknown")
                if isinstance(created, str) and "T" in created:
                    created = created.split("T")[0]
                memory_table.add_row(str(i+1), text[:60] + "..." if len(text) > 60 else text, created)
            
            console.print(memory_table)
            console.print(f"[cyan]Total memories: {len(memories)}[/cyan]")
        else:
            console.print("[yellow]No memories found in Mem0[/yellow]")
            
    except Exception as e:
        console.print(f"[red]Error fetching Mem0 memories: {e}[/red]")


async def simulate_data_flow(phone_number: str):
    """Simulate and display the complete data flow"""
    console.print("\n[bold magenta]Data Flow Simulation[/bold magenta]")
    
    # Step 1: Check if user exists in MongoDB
    user, profile = await check_mongodb_data(phone_number)
    
    # Step 2: Create new session (simulating user starting conversation)
    console.print("\n[cyan]Creating new session...[/cyan]")
    
    redis_client = await redis.from_url(
        f"redis://{os.getenv('REDIS_HOST', 'localhost')}:{os.getenv('REDIS_PORT', 6379)}"
    )
    
    # Clear existing session to simulate new conversation
    await redis_client.delete(f"session:{phone_number}")
    
    session_manager = SessionManager(redis_client)
    session = await session_manager.get_session(phone_number)
    
    # Check if MongoDB data was loaded
    if session.get("db_data_loaded"):
        console.print("[green]✓ Session successfully loaded data from MongoDB[/green]")
    else:
        console.print("[red]✗ Session did not load MongoDB data[/red]")
    
    # Step 3: Check Mem0 memories
    await check_mem0_memories(phone_number)
    
    # Step 4: Show data flow summary
    summary = Panel.fit(
        f"""[bold]Data Flow Summary for {phone_number}[/bold]
        
1. [cyan]MongoDB → Session[/cyan]: {"✓ Loaded" if session.get("db_data_loaded") else "✗ Not loaded"}
2. [cyan]Conversation → Mem0[/cyan]: Will extract facts during chat
3. [cyan]Mem0 → MongoDB[/cyan]: Sync service updates profiles
        
[yellow]Current State:[/yellow]
- User in DB: {"Yes" if user else "No"}
- Profile in DB: {"Yes" if profile else "No"}
- Session active: Yes
- Memories count: Check above
        """,
        title="Flow Status",
        border_style="green"
    )
    
    console.print(summary)
    
    await redis_client.close()


async def main():
    """Main monitoring function"""
    console.print("[bold]AI Personal Shopper - Data Flow Monitor[/bold]\n")
    
    # Get phone number
    phone_number = input("Enter phone number (with country code, e.g., +919876543210): ")
    
    while True:
        console.clear()
        console.print("[bold]AI Personal Shopper - Data Flow Monitor[/bold]\n")
        console.print(f"Monitoring: {phone_number}\n")
        
        menu = """
[1] Check MongoDB Data
[2] Check Session Data
[3] Check Mem0 Memories
[4] Simulate Complete Data Flow
[5] Change Phone Number
[6] Exit

Choose option: """
        
        choice = input(menu)
        
        if choice == "1":
            await check_mongodb_data(phone_number)
        elif choice == "2":
            await check_session_data(phone_number)
        elif choice == "3":
            await check_mem0_memories(phone_number)
        elif choice == "4":
            await simulate_data_flow(phone_number)
        elif choice == "5":
            phone_number = input("\nEnter new phone number: ")
            continue
        elif choice == "6":
            break
        else:
            console.print("[red]Invalid option[/red]")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    asyncio.run(main())