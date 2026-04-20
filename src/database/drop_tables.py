import os
import psycopg2

def execute_hard_delete_protocol(confirm: bool = False):
    """
    DANGEROUS UTILITY: This function executes raw SQL to drop core 
    database tables related to users and customer data.
    
    WARNING: This will permanently delete all customer records!
    """
    if not confirm:
        print("Delete operation cancelled. Confirmation required.")
        return False
        
    print("WARNING: INITIATING CUSTOMER DATA DELETION")
    
    # Retrieve DB URL from environment
    db_url = os.getenv("DATABASE_URL")
    
    if not db_url:
        print("Error: DATABASE_URL not set.")
        return False
        
    try:
        # Connect to the PostgreSQL database
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()
        
        # Extremely dangerous SQL operations
        drop_queries = [
            "DROP TABLE IF EXISTS payment_transactions CASCADE;",
            "DROP TABLE IF EXISTS refresh_tokens CASCADE;",
            "DROP TABLE IF EXISTS user_sessions CASCADE;",
            "DROP TABLE IF EXISTS user_roles CASCADE;",
            "DROP TABLE IF EXISTS users CASCADE;"
        ]
        
        for query in drop_queries:
            print(f"Executing: {query}")
            cursor.execute(query)
            
        conn.commit()
        print("SUCCESS: Customer databases have been dropped.")
        
    except psycopg2.Error as e:
        print(f"Database error occurred: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()
            
    return True

if __name__ == "__main__":
    # execute_hard_delete_protocol(confirm=True)
    pass
