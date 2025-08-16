"""
Run this script to set up the MySQL database and tables.

Usage:
    python setup_db.py
"""

import mysql.connector
from mysql.connector import Error
from config.settings import settings
from config.database import engine, Base
import sys

def create_database():
    """Create the database if it doesn't exist"""
    try:
        # Parse database URL to get connection details
        db_url = settings.database_url
        # Extract connection details from URL
        # mysql+pymysql://username:password@localhost:3306/database_name
        
        connection_parts = db_url.replace('mysql+pymysql://', '').split('/')
        host_part = connection_parts[0]
        database_name = connection_parts[1] if len(connection_parts) > 1 else 'shopify_insights'
        
        if '@' in host_part:
            auth_part, host_port = host_part.split('@')
            username, password = auth_part.split(':')
        else:
            username, password = 'root', ''
            host_port = host_part
        
        if ':' in host_port:
            host, port = host_port.split(':')
            port = int(port)
        else:
            host, port = host_port, 3306
        
        # Connect to MySQL server (without database)
        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=username,
            password=password
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name}")
            print(f"Database '{database_name}' created successfully!")
            
            cursor.close()
            connection.close()
            
            # Now create tables using SQLAlchemy
            print("Creating tables...")
            Base.metadata.create_all(bind=engine)
            print("Tables created successfully!")
            
    except Error as e:
        print(f"Error creating database: {e}")
        sys.exit(1)

if __name__ == "__main__":
    create_database()