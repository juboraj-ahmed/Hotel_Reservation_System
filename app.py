# app.py
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from datetime import datetime
import os

# Set DPI awareness for high-resolution displays on Windows
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# Import Matplotlib and configure backend for Tkinter integration
import matplotlib
matplotlib.use("TkAgg")

# Import modular components
from db_connection import get_db_connection
from auth import authenticate_user, hash_password
from bookings import BookingsTab
from analytics import AnalyticsTab
from guest_portal import GuestBookTab, GuestBookingsListTab

class HotelApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configure CustomTkinter settings
        ctk.set_appearance_mode("System")  # Modes: "System", "Dark", "Light"
        ctk.set_default_color_theme("blue")  # Themes: "blue", "green", "dark-blue"
        
        self.title("Grand Horizon Hotel - Reservation & Booking System")
        self.geometry("1100x720")
        self.minsize(1000, 650)
        
        # Application session state
        self.db_conn = None
        self.current_user = None
        self.current_role = None
        
        # Apply standard Treeview styles (since CustomTkinter doesn't have CTkTreeview)
        self.apply_styles()
        
        # Handle clean socket closure on exit
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Create container for changing views
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)
        
        # Step 1: Connect to database
        self.attempt_connection()

    def attempt_connection(self):
        """Attempts connection to the database. Shows retry screen on failure."""
        self.db_conn = get_db_connection()
        if self.db_conn:
            # Clear container and show login
            for widget in self.container.winfo_children():
                widget.destroy()
            self.show_login_screen()
        else:
            self.show_connection_error_screen()

    def show_connection_error_screen(self):
        """Displays a clean error page with a retry action if the database is offline."""
        for widget in self.container.winfo_children():
            widget.destroy()
            
        error_frame = ctk.CTkFrame(self.container, corner_radius=12)
        error_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        title_lbl = ctk.CTkLabel(error_frame, text="Database Connection Offline", font=("Segoe UI", 18, "bold"), text_color="#ef4444")
        title_lbl.pack(pady=(20, 15), padx=30)
        
        desc_lbl = ctk.CTkLabel(
            error_frame, 
            text="Could not establish connection to the MySQL database server.\n"
                 "Please ensure MySQL is running and your database exists.",
            font=("Segoe UI", 10),
            justify="center"
        )
        desc_lbl.pack(pady=(0, 20), padx=30)
        
        retry_btn = ctk.CTkButton(error_frame, text="🔄 Retry Connection", command=self.attempt_connection, font=("Segoe UI", 10, "bold"))
        retry_btn.pack(pady=(0, 20), padx=30)

    def apply_styles(self):
        """Configures clean styling for standard TTK Treeview widgets."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Base Configuration for treeview
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=30)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), relief="flat", padding=6)
        
        # Configure treeview colors depending on mode
        self.update_treeview_style()

    def update_treeview_style(self):
        """Updates treeview styles dynamically to align with customtkinter mode."""
        style = ttk.Style()
        mode = ctk.get_appearance_mode()
        if mode == "Dark":
            bg_color = "#1e293b"
            fg_color = "#ffffff"
            heading_bg = "#334155"
            selected_bg = "#4f46e5"
        else:
            bg_color = "#ffffff"
            fg_color = "#0f172a"
            heading_bg = "#e2e8f0"
            selected_bg = "#e0e7ff"
            
        style.configure("Treeview", background=bg_color, fieldbackground=bg_color, foreground=fg_color)
        style.configure("Treeview.Heading", background=heading_bg, foreground=fg_color)
        style.map("Treeview",
                  background=[("selected", selected_bg)],
                  foreground=[("selected", fg_color)])

    def show_login_screen(self):
        """Draws the clean, modern login portal using CustomTkinter."""
        self.login_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.login_frame.pack(fill="both", expand=True)
        
        card = ctk.CTkFrame(self.login_frame, corner_radius=16, width=420, height=480)
        card.pack(expand=True, pady=40, padx=40)
        card.pack_propagate(False)
        
        # App logo & title area
        logo_lbl = ctk.CTkLabel(card, text="🏨", font=("Segoe UI", 48))
        logo_lbl.pack(pady=(35, 5))
        
        title_lbl = ctk.CTkLabel(card, text="Grand Horizon Hotel", font=("Segoe UI", 22, "bold"))
        title_lbl.pack(pady=0)
        
        subtitle_lbl = ctk.CTkLabel(card, text="STAFF, ADMIN & GUEST SYSTEM GATEWAY", font=("Segoe UI", 9, "bold"), text_color="#64748b")
        subtitle_lbl.pack(pady=(0, 20))
        
        # Form fields
        usr_lbl = ctk.CTkLabel(card, text="Username", font=("Segoe UI", 10, "bold"), anchor="w")
        usr_lbl.pack(fill="x", padx=40, pady=(0, 2))
        self.usr_ent = ctk.CTkEntry(card, width=340, placeholder_text="Enter username")
        self.usr_ent.pack(padx=40, pady=(0, 12))
        self.usr_ent.focus()
        
        pwd_lbl = ctk.CTkLabel(card, text="Password", font=("Segoe UI", 10, "bold"), anchor="w")
        pwd_lbl.pack(fill="x", padx=40, pady=(0, 2))
        self.pwd_ent = ctk.CTkEntry(card, show="*", width=340, placeholder_text="Enter password")
        self.pwd_ent.pack(padx=40, pady=(0, 18))
        
        # Bind Return key to trigger login
        self.pwd_ent.bind("<Return>", lambda e: self.process_login())
        
        # Login Button
        login_btn = ctk.CTkButton(card, text="Secure Sign In", command=self.process_login, font=("Segoe UI", 11, "bold"))
        login_btn.pack(fill="x", padx=40, pady=(0, 10))
        
        # Sign up label and button
        signup_lbl = ctk.CTkLabel(card, text="New Guest?", font=("Segoe UI", 9), text_color="#64748b")
        signup_lbl.pack(pady=(5, 0))
        
        signup_btn = ctk.CTkButton(
            card, 
            text="Register New Account", 
            fg_color="transparent", 
            border_width=1, 
            border_color="#4f46e5", 
            text_color="#4f46e5", 
            command=self.show_signup_screen, 
            font=("Segoe UI", 10, "bold")
        )
        signup_btn.pack(fill="x", padx=40, pady=(2, 10))
        
        # Status Label for notifications/errors
        self.status_lbl = ctk.CTkLabel(card, text="", text_color="#ef4444", font=("Segoe UI", 9, "bold"))
        self.status_lbl.pack()

    def show_signup_screen(self):
        """Draws the guest registration screen using CustomTkinter scrollable form."""
        for widget in self.container.winfo_children():
            widget.destroy()
            
        self.signup_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.signup_frame.pack(fill="both", expand=True)
        
        card = ctk.CTkScrollableFrame(self.signup_frame, corner_radius=16, width=420, height=540)
        card.pack(expand=True, pady=20, padx=20)
        
        logo_lbl = ctk.CTkLabel(card, text="🏨", font=("Segoe UI", 36))
        logo_lbl.pack(pady=(20, 2))
        
        title_lbl = ctk.CTkLabel(card, text="Guest Registration", font=("Segoe UI", 20, "bold"))
        title_lbl.pack(pady=(0, 2))
        
        subtitle_lbl = ctk.CTkLabel(card, text="CREATE YOUR GRAND HORIZON ACCOUNT", font=("Segoe UI", 9, "bold"), text_color="#64748b")
        subtitle_lbl.pack(pady=(0, 15))
        
        # Username
        ctk.CTkLabel(card, text="Username *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=30, pady=(0, 2))
        self.su_usr_ent = ctk.CTkEntry(card, width=340, placeholder_text="Username (alphanumeric)")
        self.su_usr_ent.pack(padx=30, pady=(0, 8))
        
        # Password
        ctk.CTkLabel(card, text="Password *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=30, pady=(0, 2))
        self.su_pwd_ent = ctk.CTkEntry(card, show="*", width=340, placeholder_text="Min 6 characters")
        self.su_pwd_ent.pack(padx=30, pady=(0, 8))
        
        # Confirm Password
        ctk.CTkLabel(card, text="Confirm Password *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=30, pady=(0, 2))
        self.su_pwd2_ent = ctk.CTkEntry(card, show="*", width=340, placeholder_text="Re-type password")
        self.su_pwd2_ent.pack(padx=30, pady=(0, 8))
        
        # Full Name
        ctk.CTkLabel(card, text="Full Name *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=30, pady=(0, 2))
        self.su_name_ent = ctk.CTkEntry(card, width=340, placeholder_text="Letters and spaces only")
        self.su_name_ent.pack(padx=30, pady=(0, 8))
        
        # Email
        ctk.CTkLabel(card, text="Email Address *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=30, pady=(0, 2))
        self.su_email_ent = ctk.CTkEntry(card, width=340, placeholder_text="e.g. name@domain.com")
        self.su_email_ent.pack(padx=30, pady=(0, 8))
        
        # Phone
        ctk.CTkLabel(card, text="Phone Number *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=30, pady=(0, 2))
        self.su_phone_ent = ctk.CTkEntry(card, width=340, placeholder_text="e.g. +1-555-0199")
        self.su_phone_ent.pack(padx=30, pady=(0, 15))
        
        # Buttons
        register_btn = ctk.CTkButton(card, text="Create Account", fg_color="#10b981", hover_color="#059669", font=("Segoe UI", 11, "bold"), command=self.process_signup)
        register_btn.pack(fill="x", padx=30, pady=(0, 8))
        
        back_btn = ctk.CTkButton(card, text="Back to Sign In", fg_color="transparent", border_width=1, border_color="#64748b", text_color="#64748b", font=("Segoe UI", 10, "bold"), command=self.show_login_screen_from_signup)
        back_btn.pack(fill="x", padx=30, pady=(0, 10))
        
        self.su_status_lbl = ctk.CTkLabel(card, text="", text_color="#ef4444", font=("Segoe UI", 9, "bold"))
        self.su_status_lbl.pack(pady=5)

    def show_login_screen_from_signup(self):
        for widget in self.container.winfo_children():
            widget.destroy()
        self.show_login_screen()

    def process_signup(self):
        """Processes the guest registration form."""
        username = self.su_usr_ent.get().strip()
        password = self.su_pwd_ent.get()
        pwd2 = self.su_pwd2_ent.get()
        fullname = self.su_name_ent.get().strip()
        email = self.su_email_ent.get().strip()
        phone = self.su_phone_ent.get().strip()
        
        if not username or not password or not pwd2 or not fullname or not email or not phone:
            self.su_status_lbl.configure(text="⚠️ All fields are required.")
            return
            
        if not username.isalnum() or len(username) < 3:
            self.su_status_lbl.configure(text="❌ Username must be alphanumeric and >= 3 characters.")
            return

        if len(password) < 6:
            self.su_status_lbl.configure(text="❌ Password must be at least 6 characters long.")
            return

        if password != pwd2:
            self.su_status_lbl.configure(text="⚠️ Passwords do not match.")
            return

        if not all(c.isalpha() or c.isspace() for c in fullname) or len(fullname) < 2:
            self.su_status_lbl.configure(text="❌ Full Name must contain only letters and spaces.")
            return

        if "@" not in email or "." not in email or email.count("@") != 1 or email.startswith("@") or email.endswith("@") or email.endswith("."):
            self.su_status_lbl.configure(text="⚠️ Invalid email format.")
            return

        if not all(c.isdigit() or c in "+-() " for c in phone) or len(phone) < 7:
            self.su_status_lbl.configure(text="❌ Phone number must be >= 7 chars (digits and +-() ).")
            return
            
        from repository import UserRepository
        user_repo = UserRepository(self.db_conn)
        try:
            if user_repo.check_username_exists(username):
                self.su_status_lbl.configure(text="❌ Username already taken.")
                return
                
            if user_repo.check_email_exists(email):
                self.su_status_lbl.configure(text="❌ Email address already registered.")
                return
                
            pwd_hash = hash_password(password)
            user_repo.register_guest_user(username, pwd_hash, fullname, email, phone)
            
            messagebox.showinfo("Success", "Account created successfully! You can now log in.")
            self.show_login_screen_from_signup()
            
        except Exception as err:
            self.su_status_lbl.configure(text=f"❌ Registration error: {err}")
 
    def process_login(self):
        """Authenticates credentials against database and starts dashboard session."""
        username = self.usr_ent.get().strip()
        password = self.pwd_ent.get()
        
        if not username or not password:
            self.status_lbl.configure(text="⚠️ Username and password cannot be empty.")
            return
            
        user = authenticate_user(self.db_conn, username, password)
        if user:
            self.current_user = user['username']
            self.current_role = user['role']
            self.current_user_id = user['user_id']
            
            if self.current_role == 'Guest':
                from repository import UserRepository
                user_repo = UserRepository(self.db_conn)
                try:
                    guest_profile = user_repo.get_guest_by_user_id(self.current_user_id)
                    if guest_profile:
                        self.current_guest_id = guest_profile['guest_id']
                        self.current_guest_fullname = guest_profile['fullname']
                    else:
                        messagebox.showerror("Error", "Guest profile not found for this user account.")
                        return
                except Exception as err:
                    messagebox.showerror("Database Error", f"Error loading guest profile: {err}")
                    return
            
            # Transition to Dashboard
            self.login_frame.destroy()
            if self.current_role == 'Guest':
                self.show_guest_dashboard()
            else:
                self.show_dashboard()
        else:
            self.status_lbl.configure(text="❌ Invalid credentials. Access denied.")
            self.pwd_ent.delete(0, tk.END)

    def show_dashboard(self):
        """Builds the main dashboard viewport, setup with CTkTabview tabs."""
        # Top Global Navigation Bar
        header = ctk.CTkFrame(self.container, corner_radius=0, height=60)
        header.pack(fill="x")
        
        # Title Left
        title_lbl = ctk.CTkLabel(header, text="🏨 Grand Horizon Hotel System", font=("Segoe UI", 16, "bold"))
        title_lbl.pack(side="left", padx=20, pady=15)
        
        # Session info and logout Right
        logout_btn = ctk.CTkButton(header, text="Sign Out", fg_color="#ef4444", hover_color="#dc2626", width=80, font=("Segoe UI", 10, "bold"), command=self.process_logout)
        logout_btn.pack(side="right", padx=20, pady=15)
        
        session_info = f"Logged in: {self.current_user} ({self.current_role})"
        session_lbl = ctk.CTkLabel(header, text=session_info, font=("Segoe UI", 10, "bold"), text_color="#94a3b8")
        session_lbl.pack(side="right", padx=(0, 10), pady=15)
        
        # Main Tabbed CTkTabview Frame
        self.tabview = ctk.CTkTabview(self.container)
        self.tabview.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Add tabs
        self.tabview.add("📋 Manage Bookings")
        self.tabview.add("📊 Reporting & Analytics")
        
        # Setup Booking Tab inside the tabview's tab
        self.bookings_tab = BookingsTab(self.tabview.tab("📋 Manage Bookings"), self.db_conn, self.current_role)
        self.bookings_tab.pack(fill="both", expand=True)
        
        # Setup Analytics Tab inside the tabview's tab
        self.analytics_tab = AnalyticsTab(self.tabview.tab("📊 Reporting & Analytics"), self.db_conn, self.current_role)
        self.analytics_tab.pack(fill="both", expand=True)
        
        def on_tab_changed():
            selected_tab = self.tabview.get()
            # Update treeview styles dynamically depending on theme
            self.update_treeview_style()
            if "Manage Bookings" in selected_tab:
                self.bookings_tab.load_active_data()
            elif "Reporting & Analytics" in selected_tab:
                self.analytics_tab.run_aggregation_queries()
                
        self.tabview.configure(command=on_tab_changed)
        
        # Trigger initial tab loading
        self.bookings_tab.load_active_data()

    def show_guest_dashboard(self):
        """Builds the guest dashboard viewport, setup with guest CTkTabview tabs."""
        # Top Global Navigation Bar
        header = ctk.CTkFrame(self.container, corner_radius=0, height=60)
        header.pack(fill="x")
        
        # Title Left
        title_lbl = ctk.CTkLabel(header, text="🏨 Grand Horizon Hotel - Guest Portal", font=("Segoe UI", 16, "bold"))
        title_lbl.pack(side="left", padx=20, pady=15)
        
        # Session info and logout Right
        logout_btn = ctk.CTkButton(header, text="Sign Out", fg_color="#ef4444", hover_color="#dc2626", width=80, font=("Segoe UI", 10, "bold"), command=self.process_logout)
        logout_btn.pack(side="right", padx=20, pady=15)
        
        session_info = f"Welcome, {self.current_guest_fullname} (Guest)"
        session_lbl = ctk.CTkLabel(header, text=session_info, font=("Segoe UI", 10, "bold"), text_color="#94a3b8")
        session_lbl.pack(side="right", padx=(0, 10), pady=15)
        
        # Main Tabbed CTkTabview Frame
        self.tabview = ctk.CTkTabview(self.container)
        self.tabview.pack(fill="both", expand=True, padx=15, pady=15)
        
        self.tabview.add("🏨 Browse & Book Rooms")
        self.tabview.add("💳 My Reservations & Payments")
        
        # Setup Guest Book Tab
        self.guest_book_tab = GuestBookTab(self.tabview.tab("🏨 Browse & Book Rooms"), self.db_conn, self.current_guest_id)
        self.guest_book_tab.pack(fill="both", expand=True)
        
        # Setup Guest Bookings List Tab
        self.guest_bookings_tab = GuestBookingsListTab(self.tabview.tab("💳 My Reservations & Payments"), self.db_conn, self.current_guest_id, self.guest_book_tab)
        self.guest_bookings_tab.pack(fill="both", expand=True)
        
        self.guest_book_tab.set_bookings_tab(self.guest_bookings_tab)
        
        def on_guest_tab_changed():
            selected_tab = self.tabview.get()
            self.update_treeview_style()
            if "Browse & Book Rooms" in selected_tab:
                self.guest_book_tab.load_active_data()
            elif "My Reservations & Payments" in selected_tab:
                self.guest_bookings_tab.refresh_bookings()
                
        self.tabview.configure(command=on_guest_tab_changed)
        
        # Trigger initial loading
        self.guest_book_tab.load_active_data()

    def process_logout(self):
        """Clears sessions and prompts back to the secure login window."""
        self.current_user = None
        self.current_role = None
        
        # Clean components
        for widget in self.container.winfo_children():
            widget.destroy()
            
        # Re-verify and login
        self.attempt_connection()

    def on_close(self):
        """Explicit database connection closure and window cleanup to prevent socket leaks."""
        if self.db_conn and self.db_conn.is_connected():
            try:
                self.db_conn.close()
            except Exception:
                pass
        self.destroy()

if __name__ == '__main__':
    app = HotelApp()
    app.mainloop()
