"""
Update Configuration Script for Followup System Migration
Updates environment variables and configuration to use Core_db
"""
import os
import sys
from pathlib import Path
from typing import Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def update_env_file(env_path: str = ".env"):
    """Update .env file to use Core_db instead of Onestep"""
    try:
        env_file = Path(env_path)
        
        if not env_file.exists():
            logger.warning(f"{env_path} not found. Please create it from .env.example")
            return False
            
        # Read current env file
        with open(env_file, 'r') as f:
            lines = f.readlines()
            
        # Update DB_NAME
        updated_lines = []
        db_name_found = False
        
        for line in lines:
            if line.strip().startswith('DB_NAME='):
                updated_lines.append('DB_NAME=Core_db\n')
                db_name_found = True
                logger.info("Updated DB_NAME to Core_db")
            else:
                updated_lines.append(line)
                
        # If DB_NAME not found, add it
        if not db_name_found:
            updated_lines.append('\n# Database configuration for followup system\n')
            updated_lines.append('DB_NAME=Core_db\n')
            logger.info("Added DB_NAME=Core_db to configuration")
            
        # Backup original file
        backup_path = f"{env_path}.backup"
        with open(backup_path, 'w') as f:
            f.writelines(lines)
        logger.info(f"Created backup at {backup_path}")
        
        # Write updated file
        with open(env_file, 'w') as f:
            f.writelines(updated_lines)
            
        logger.info(f"Updated {env_path} successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error updating env file: {e}")
        return False


def display_migration_summary():
    """Display summary of the migration changes"""
    print("\n" + "="*60)
    print("FOLLOWUP SYSTEM MIGRATION SUMMARY")
    print("="*60)
    print("\n✅ COMPLETED TASKS:")
    print("1. Created followup_events collection in Core_db with indexes")
    print("2. Migrated users from Client_db to Core_db as 'customers'")
    print("3. Migrated customer_profiles from Client_db to Core_db")
    print("4. Updated followup_service.py to use Core_db")
    print("\n📋 NEW COLLECTION STRUCTURE IN CORE_DB:")
    print("- followup_events: Tracks cart abandonment and order review events")
    print("- customers: User information (migrated from Client_db.users)")
    print("- customer_profiles: Customer preferences and analytics")
    print("\n🔧 CONFIGURATION CHANGES:")
    print("- DB_NAME environment variable should be set to 'Core_db'")
    print("- All followup services will now use Core_db")
    print("\n📌 IMPORTANT NOTES:")
    print("- Original data in Client_db remains unchanged")
    print("- All migrated documents include migration metadata")
    print("- Phone number is the primary identifier across collections")
    print("\n" + "="*60)


def check_current_config():
    """Check current configuration"""
    logger.info("\nCurrent Configuration:")
    logger.info(f"MONGODB_URI: {'Set' if os.getenv('MONGODB_URI') else 'Not set'}")
    logger.info(f"DB_NAME: {os.getenv('DB_NAME', 'Not set')}")
    
    # Check if .env file exists
    env_files = ['.env', '.env.local', '.env.production']
    for env_file in env_files:
        if Path(env_file).exists():
            logger.info(f"Found: {env_file}")


def main():
    """Main function"""
    logger.info("Starting followup system configuration update...")
    
    # Display current configuration
    check_current_config()
    
    # Ask user for confirmation
    print("\nThis script will update your configuration to use Core_db for the followup system.")
    response = input("Do you want to proceed? (yes/no): ").lower().strip()
    
    if response != 'yes':
        logger.info("Configuration update cancelled")
        return
        
    # Update .env file
    env_updated = update_env_file()
    
    if env_updated:
        # Display migration summary
        display_migration_summary()
        
        print("\n✅ Configuration update complete!")
        print("\n🚀 NEXT STEPS:")
        print("1. Restart your application to use the new configuration")
        print("2. Test the followup system with the new database")
        print("3. Monitor logs for any issues")
        
    else:
        logger.error("Configuration update failed. Please check the logs.")


if __name__ == "__main__":
    main()