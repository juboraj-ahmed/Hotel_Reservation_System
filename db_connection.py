# db_connection.py
import os
import tkinter as tk
from tkinter import messagebox
from dotenv import load_dotenv

# Load optional environment variables from .env in the parent or current directory
load_dotenv(override=True)
if not os.path.exists(".env"):
    parent_dir = os.path.dirname(os.path.abspath(__file__))
    for _ in range(3):
        env_path = os.path.join(parent_dir, ".env")
        if os.path.exists(env_path):
            load_dotenv(env_path, override=True)
            break
        new_parent = os.path.dirname(parent_dir)
        if new_parent == parent_dir:
            break
        parent_dir = new_parent

def get_db_connection():
    """
    Establishes and returns a connection to the MySQL database.
    Displays a Tkinter error message box if the connection fails or if the connector is missing.
    """
    try:
        import mysql.connector
    except ImportError:
        root = tk.Tk()
        root.withdraw()  # Hide main window
        messagebox.showerror(
            "Dependency Error", 
            "The library 'mysql-connector-python' is not installed.\n"
            "Please run: pip install mysql-connector-python"
        )
        root.destroy()
        return None

    # Retrieve connection details from environment or use standard defaults
    db_host = os.getenv("DB_HOST", "localhost")
    db_user = os.getenv("DB_USER", "root")
    db_password = os.getenv("DB_PASSWORD", "")
    db_name = os.getenv("DB_NAME", "hotel_management")

    try:
        connection = mysql.connector.connect(
            host=db_host,
            user=db_user,
            password=db_password,
            database=db_name,
            auth_plugin="mysql_native_password"  # Ensures compatibility with legacy/newer MySQL servers
        )
        return connection
    except mysql.connector.Error as err:
        # Create a temporary Tkinter root to show the messagebox if no app loop is running
        root = tk.Tk()
        root.withdraw()
        
        error_msg = (
            f"Failed to connect to the MySQL database server at {db_host}.\n\n"
            f"Error Details: {err}\n\n"
            "Please verify that:\n"
            "1. Your MySQL server is running.\n"
            "2. The 'hotel_management' database exists (run schema.sql first).\n"
            f"3. Credentials are correct (User: {db_user})."
        )
        messagebox.showerror("Database Connection Error", error_msg)
        root.destroy()
        return None
