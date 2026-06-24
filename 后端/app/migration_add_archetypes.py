"""Manual migration: add Phase 1.5 personality/world fields.

Run this script inside the backend container or with the backend venv activated:
    python -m app.migration_add_archetypes
"""

import asyncio
from app.database import engine
from sqlalchemy import text

MIGRATIONS = [
    # World - new fields
    """
    ALTER TABLE worlds ADD COLUMN IF NOT EXISTS genre VARCHAR(64) DEFAULT '';
    """,
    """
    ALTER TABLE worlds ADD COLUMN IF NOT EXISTS central_conflict TEXT DEFAULT '';
    """,
    """
    ALTER TABLE worlds ADD COLUMN IF NOT EXISTS initial_scene TEXT DEFAULT '';
    """,
    # Character - new fields
    """
    ALTER TABLE characters ADD COLUMN IF NOT EXISTS role_archetype VARCHAR(32) DEFAULT '';
    """,
    """
    ALTER TABLE characters ADD COLUMN IF NOT EXISTS core_values JSON DEFAULT '[]';
    """,
    """
    ALTER TABLE characters ADD COLUMN IF NOT EXISTS core_fears JSON DEFAULT '[]';
    """,
    """
    ALTER TABLE characters ADD COLUMN IF NOT EXISTS core_desires JSON DEFAULT '[]';
    """,
    """
    ALTER TABLE characters ADD COLUMN IF NOT EXISTS speech_style TEXT DEFAULT '';
    """,
]


async def run():
    async with engine.begin() as conn:
        for sql in MIGRATIONS:
            try:
                await conn.execute(text(sql))
                print(f"  OK: {sql[:60]}...")
            except Exception as e:
                print(f"  SKIP: {sql[:60]}... ({e})")
    print("\nMigration complete.")


if __name__ == "__main__":
    asyncio.run(run())
