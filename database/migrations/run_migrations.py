#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database Migration Script for Admin Panel Updates
Applies all pending migrations to the database
"""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from backend.app.database import engine, get_db_connection
from backend.app.logging_manager import logger_manager


async def run_migration_file(connection, migration_file: Path):
    """Run a single migration SQL file"""
    try:
        logger_manager.info(f"Applying migration: {migration_file.name}")
        print(f"\n{'='*60}")
        print(f"Applying migration: {migration_file.name}")
        print(f"{'='*60}")

        # Read SQL file
        sql_content = migration_file.read_text(encoding='utf-8')

        # Split into individual statements (basic split by semicolon)
        statements = [s.strip() for s in sql_content.split(';') if s.strip() and not s.strip().startswith('--')]

        # Execute each statement
        for statement in statements:
            if statement:
                await connection.execute(text(statement))

        logger_manager.info(f"Successfully applied: {migration_file.name}")
        print(f"[SUCCESS] Successfully applied: {migration_file.name}")
        return True

    except Exception as e:
        logger_manager.error(f"Error applying migration {migration_file.name}: {str(e)}")
        print(f"[ERROR] Error applying migration {migration_file.name}:")
        print(f"   {str(e)}")
        return False


async def run_all_migrations():
    """Run all migration files in order"""
    # Get migrations directory
    migrations_dir = Path(__file__).parent

    # Define migration order
    migration_files = [
        "add_fields_to_companies.sql",
        "add_csv_fields_to_shuttles.sql",
        "add_csv_fields_to_shuttle_schedules.sql"
    ]

    print("\n" + "="*60)
    print("DATABASE MIGRATION SCRIPT")
    print("="*60)
    print(f"Migrations directory: {migrations_dir}")
    print(f"Total migrations to apply: {len(migration_files)}")
    print("="*60 + "\n")

    # Get database connection
    try:
        connection = await get_db_connection()
        logger_manager.info("Database connection established")
        print("[SUCCESS] Database connection established\n")
    except Exception as e:
        logger_manager.error(f"Failed to connect to database: {str(e)}")
        print(f"[ERROR] Failed to connect to database: {str(e)}")
        return False

    success_count = 0
    failed_migrations = []

    try:
        # Run each migration
        for migration_file_name in migration_files:
            migration_file = migrations_dir / migration_file_name

            if not migration_file.exists():
                print(f"[WARNING] Migration file not found: {migration_file_name}")
                logger_manager.warning(f"Migration file not found: {migration_file_name}")
                continue

            success = await run_migration_file(connection, migration_file)

            if success:
                success_count += 1
            else:
                failed_migrations.append(migration_file_name)

        # Final summary
        print("\n" + "="*60)
        print("MIGRATION SUMMARY")
        print("="*60)
        print(f"Total migrations: {len(migration_files)}")
        print(f"Successful: {success_count}")
        print(f"Failed: {len(failed_migrations)}")

        if failed_migrations:
            print(f"\n[ERROR] Failed migrations:")
            for failed in failed_migrations:
                print(f"   - {failed}")
            print("="*60 + "\n")
            return False
        else:
            print("\n[SUCCESS] All migrations applied successfully!")
            print("="*60 + "\n")
            logger_manager.info("All migrations completed successfully")
            return True

    except Exception as e:
        logger_manager.error(f"Unexpected error during migrations: {str(e)}")
        print(f"\n[ERROR] Unexpected error: {str(e)}\n")
        return False
    finally:
        await connection.close()
        logger_manager.info("Database connection closed")


async def check_migration_status():
    """Check which tables exist and their columns"""
    try:
        connection = await get_db_connection()

        print("\n" + "="*60)
        print("CHECKING DATABASE STATUS")
        print("="*60 + "\n")

        # Check companies table
        result = await connection.fetch("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'companies'
            ORDER BY ordinal_position
        """)

        print("Companies table columns:")
        for row in result:
            nullable = "NULL" if row['is_nullable'] == 'YES' else "NOT NULL"
            print(f"  - {row['column_name']}: {row['data_type']} ({nullable})")

        # Check shuttles table
        result = await connection.fetch("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'shuttles'
            ORDER BY ordinal_position
        """)

        print("\nShuttles table columns:")
        for row in result:
            nullable = "NULL" if row['is_nullable'] == 'YES' else "NOT NULL"
            print(f"  - {row['column_name']}: {row['data_type']} ({nullable})")

        # Check shuttle_schedules table
        result = await connection.fetch("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'shuttle_schedules'
            ORDER BY ordinal_position
        """)

        print("\nShuttle_schedules table columns:")
        for row in result:
            nullable = "NULL" if row['is_nullable'] == 'YES' else "NOT NULL"
            print(f"  - {row['column_name']}: {row['data_type']} ({nullable})")

        print("\n" + "="*60 + "\n")

        await connection.close()

    except Exception as e:
        print(f"[ERROR] Error checking database status: {str(e)}\n")


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Run database migrations')
    parser.add_argument('--check', action='store_true', help='Check database status without running migrations')
    args = parser.parse_args()

    if args.check:
        await check_migration_status()
    else:
        success = await run_all_migrations()

        if success:
            print("\n[SUCCESS] Migration complete! Your database is ready for the admin panel.\n")
            sys.exit(0)
        else:
            print("\n[WARNING] Some migrations failed. Please check the errors above.\n")
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
