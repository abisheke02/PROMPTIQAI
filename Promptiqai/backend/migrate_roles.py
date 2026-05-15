import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.audit import _get_engine, text

def migrate_roles():
    """Migrates legacy user roles to the new standard ('analyst', 'manager', 'admin')."""
    print("Starting user role migration...")
    try:
        engine = _get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("UPDATE users SET role = 'analyst' WHERE role IS NULL OR role = 'legacy' OR role = 'guest'"))
            conn.commit()
            print(f"Migration complete. Updated {result.rowcount} rows.")
    except Exception as e:
        print(f"Error during migration: {e}")

if __name__ == '__main__':
    migrate_roles()
