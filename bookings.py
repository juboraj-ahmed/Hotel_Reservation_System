# bookings.py
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from datetime import datetime

class BookingsTab(ctk.CTkFrame):
    def __init__(self, parent, db_conn, user_role):
        super().__init__(parent, fg_color="transparent")
        self.db_conn = db_conn
        self.user_role = user_role
        self.selected_reservation_id = None
        
        self.guest_map = {}
        self.room_map = {}
        
        self.build_ui()

    def build_ui(self):
        self.columnconfigure(0, weight=2, minsize=380)
        self.columnconfigure(1, weight=3, minsize=550)
        self.rowconfigure(0, weight=1)
        
        # Left card: Reservation Form
        left_card = ctk.CTkFrame(self, corner_radius=12)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)
        
        form_title = ctk.CTkLabel(left_card, text="Reservation Form", font=("Segoe UI", 14, "bold"))
        form_title.pack(anchor="w", padx=20, pady=(20, 15))
        
        guest_frame = ctk.CTkFrame(left_card, fg_color="transparent")
        guest_frame.pack(fill="x", padx=20, pady=(0, 12))
        
        lbl_guest = ctk.CTkLabel(guest_frame, text="Select Guest *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_guest.grid(row=0, column=0, sticky="w", pady=(0, 4))
        
        self.guest_combo = ctk.CTkComboBox(guest_frame, state="readonly", width=220, values=[])
        self.guest_combo.grid(row=1, column=0, sticky="ew", padx=(0, 5))
        guest_frame.columnconfigure(0, weight=1)
        
        btn_new_guest = ctk.CTkButton(
            guest_frame, 
            text="+ New Guest", 
            width=100,
            fg_color="transparent", 
            border_width=1, 
            border_color="#64748b", 
            text_color="#64748b",
            font=("Segoe UI", 10, "bold"),
            command=self.open_new_guest_dialog
        )
        btn_new_guest.grid(row=1, column=1, sticky="e")
        
        lbl_room = ctk.CTkLabel(left_card, text="Select Room *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_room.pack(fill="x", padx=20, pady=(0, 4))
        
        self.room_combo = ctk.CTkComboBox(
            left_card, 
            state="readonly", 
            values=[],
            command=lambda val: self.update_estimated_total()
        )
        self.room_combo.pack(fill="x", padx=20, pady=(0, 12))
        
        lbl_checkin = ctk.CTkLabel(left_card, text="Check-In Date (YYYY-MM-DD) *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_checkin.pack(fill="x", padx=20, pady=(0, 4))
        
        self.check_in_var = tk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
        self.check_in_ent = ctk.CTkEntry(left_card, textvariable=self.check_in_var)
        self.check_in_ent.pack(fill="x", padx=20, pady=(0, 12))
        self.check_in_ent.bind("<KeyRelease>", lambda e: self.update_estimated_total())
        
        lbl_checkout = ctk.CTkLabel(left_card, text="Check-Out Date (YYYY-MM-DD) *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_checkout.pack(fill="x", padx=20, pady=(0, 4))
        
        self.check_out_var = tk.StringVar()
        self.check_out_ent = ctk.CTkEntry(left_card, textvariable=self.check_out_var)
        self.check_out_ent.pack(fill="x", padx=20, pady=(0, 15))
        self.check_out_ent.bind("<KeyRelease>", lambda e: self.update_estimated_total())
        
        # Calculation summary frame
        summary_frame = ctk.CTkFrame(left_card, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        summary_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        summary_title = ctk.CTkLabel(summary_frame, text=" Booking Calculation Summary ", font=("Segoe UI", 10, "bold"), text_color="#4f46e5")
        summary_title.pack(anchor="w", padx=15, pady=(8, 2))
        
        self.days_lbl = ctk.CTkLabel(summary_frame, text="Nights: 0", font=("Segoe UI", 9, "bold"))
        self.days_lbl.pack(anchor="w", padx=15, pady=2)
        
        self.total_cost_lbl = ctk.CTkLabel(summary_frame, text="Estimated Total: $0.00", font=("Segoe UI", 11, "bold"), text_color="#4f46e5")
        self.total_cost_lbl.pack(anchor="w", padx=15, pady=(2, 8))
        
        btn_frame = ctk.CTkFrame(left_card, fg_color="transparent")
        btn_frame.pack(fill="x", side="bottom", padx=20, pady=20)
        
        self.btn_add = ctk.CTkButton(btn_frame, text="Book Room", font=("Segoe UI", 11, "bold"), command=self.create_booking)
        self.btn_add.pack(fill="x", pady=(0, 8))
        
        self.btn_update = ctk.CTkButton(
            btn_frame, 
            text="Update Booking", 
            fg_color="#10b981", 
            hover_color="#059669", 
            state="disabled", 
            font=("Segoe UI", 11, "bold"),
            command=self.update_booking
        )
        self.btn_update.pack(fill="x", pady=(0, 8))
        
        self.btn_clear = ctk.CTkButton(
            btn_frame, 
            text="Reset / Clear", 
            fg_color="transparent", 
            border_width=1, 
            border_color="#64748b", 
            text_color="#64748b",
            font=("Segoe UI", 10, "bold"),
            command=self.reset_form
        )
        self.btn_clear.pack(fill="x")

        # Right panel: List & Search
        right_panel = ctk.CTkFrame(self, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(1, weight=1)
        
        search_card = ctk.CTkFrame(right_panel, corner_radius=12)
        search_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        search_lbl = ctk.CTkLabel(search_card, text="Search Booking", font=("Segoe UI", 10, "bold"), anchor="w")
        search_lbl.grid(row=0, column=0, sticky="w", columnspan=2, padx=15, pady=(10, 2))
        
        self.search_ent = ctk.CTkEntry(search_card, placeholder_text="Search guest name or room number...")
        self.search_ent.grid(row=1, column=0, sticky="ew", padx=(15, 10), pady=(0, 15))
        self.search_ent.bind("<KeyRelease>", lambda e: self.filter_reservations())
        
        btn_search = ctk.CTkButton(
            search_card, 
            text="🔍 Search", 
            width=80, 
            fg_color="transparent", 
            border_width=1, 
            border_color="#64748b", 
            text_color="#64748b",
            font=("Segoe UI", 10, "bold"),
            command=self.filter_reservations
        )
        btn_search.grid(row=1, column=1, sticky="e", padx=(0, 15), pady=(0, 15))
        search_card.columnconfigure(0, weight=1)
        
        tree_card = ctk.CTkFrame(right_panel, corner_radius=12)
        tree_card.grid(row=1, column=0, sticky="nsew")
        tree_card.columnconfigure(0, weight=1)
        tree_card.rowconfigure(1, weight=1)
        
        list_title = ctk.CTkLabel(tree_card, text="Active Reservations & Bookings", font=("Segoe UI", 12, "bold"))
        list_title.grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))
        
        tree_scroll_y = ttk.Scrollbar(tree_card, orient="vertical")
        tree_scroll_y.grid(row=1, column=1, sticky="ns", pady=(0, 5))
        
        tree_scroll_x = ttk.Scrollbar(tree_card, orient="horizontal")
        tree_scroll_x.grid(row=2, column=0, sticky="ew", padx=(15, 0), pady=(0, 10))
        
        columns = ("id", "guest", "email", "room", "type", "checkin", "checkout", "total", "status")
        self.tree = ttk.Treeview(
            tree_card, 
            columns=columns, 
            show="headings", 
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set
        )
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(15, 0), pady=(0, 5))
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        self.tree.heading("id", text="Res ID")
        self.tree.heading("guest", text="Guest Name")
        self.tree.heading("email", text="Email")
        self.tree.heading("room", text="Room #")
        self.tree.heading("type", text="Room Type")
        self.tree.heading("checkin", text="Check-In")
        self.tree.heading("checkout", text="Check-Out")
        self.tree.heading("total", text="Total Paid")
        self.tree.heading("status", text="Status")
        
        self.tree.column("id", width=55, minwidth=50, anchor="center")
        self.tree.column("guest", width=110, minwidth=100, anchor="w")
        self.tree.column("email", width=120, minwidth=100, anchor="w")
        self.tree.column("room", width=65, minwidth=60, anchor="center")
        self.tree.column("type", width=80, minwidth=70, anchor="center")
        self.tree.column("checkin", width=85, minwidth=80, anchor="center")
        self.tree.column("checkout", width=85, minwidth=80, anchor="center")
        self.tree.column("total", width=85, minwidth=80, anchor="e")
        self.tree.column("status", width=85, minwidth=80, anchor="center")
        
        self.tree.bind("<<TreeviewSelect>>", self.on_row_selected)
        
        control_panel = ctk.CTkFrame(tree_card, fg_color="transparent")
        control_panel.grid(row=3, column=0, columnspan=2, sticky="ew", padx=15, pady=(5, 15))
        
        role_note = "🛑 Permanent Cancellation requires Administrator privileges."
        self.note_lbl = ctk.CTkLabel(control_panel, text=role_note, font=("Segoe UI", 9, "italic"), text_color="#ef4444")
        self.note_lbl.pack(side="left", fill="y")
        
        self.btn_delete = ctk.CTkButton(
            control_panel, 
            text="❌ Cancel Booking", 
            fg_color="#ef4444", 
            hover_color="#dc2626", 
            state="disabled", 
            font=("Segoe UI", 10, "bold"),
            command=self.delete_booking
        )
        self.btn_delete.pack(side="right")
 
        self.btn_checkout = ctk.CTkButton(
            control_panel,
            text="🧹 Check-Out (Available)",
            fg_color="transparent",
            border_width=1,
            border_color="#64748b",
            text_color="#64748b",
            state="disabled",
            font=("Segoe UI", 10, "bold"),
            command=self.set_room_available
        )
        self.btn_checkout.pack(side="right", padx=(0, 10))
 
        self.btn_checkin = ctk.CTkButton(
            control_panel,
            text="🚪 Check-In (Occupied)",
            fg_color="#10b981",
            hover_color="#059669",
            state="disabled",
            font=("Segoe UI", 10, "bold"),
            command=self.set_room_occupied
        )
        self.btn_checkin.pack(side="right", padx=(0, 10))

    def load_active_data(self):
        if self.db_conn:
            self.db_conn.rollback()
        self.refresh_guests_list()
        self.refresh_rooms_list()
        self.refresh_treeview()

    def refresh_guests_list(self):
        if not self.db_conn:
            return
        from repository import GuestRepository
        guest_repo = GuestRepository(self.db_conn)
        try:
            rows = guest_repo.get_all_guests()
            
            self.guest_map.clear()
            combobox_values = []
            for row in rows:
                display_val = f"{row['fullname']} ({row['email']}) [ID: {row['guest_id']}]"
                self.guest_map[display_val] = row['guest_id']
                combobox_values.append(display_val)
                
            self.guest_combo.configure(values=combobox_values)
        except Exception as err:
            print(f"Error loading guest profiles: {err}")

    def refresh_rooms_list(self, include_room_id=None):
        if not self.db_conn:
            return
        from repository import RoomRepository
        room_repo = RoomRepository(self.db_conn)
        try:
            rows = room_repo.get_rooms_for_booking(include_room_id=include_room_id)
            
            self.room_map.clear()
            combobox_values = []
            for row in rows:
                is_currently_selected = (include_room_id is not None and row['room_id'] == include_room_id)
                status_label = " (Currently Selected)" if is_currently_selected else ""
                display_val = f"Room {row['room_number']} - {row['room_type']} (${row['price_per_night']}/night){status_label} [ID: {row['room_id']}]"
                self.room_map[display_val] = (row['room_id'], float(row['price_per_night']))
                combobox_values.append(display_val)
                
            self.room_combo.configure(values=combobox_values)
        except Exception as err:
            print(f"Error loading room inventory: {err}")

    def refresh_treeview(self, data_list=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        if data_list is not None:
            rows = data_list
        else:
            if not self.db_conn:
                return
            from repository import ReservationRepository
            res_repo = ReservationRepository(self.db_conn)
            try:
                rows = res_repo.get_all_reservations()
            except Exception as err:
                print(f"Error loading treeview: {err}")
                return

        for row in rows:
            formatted_amount = f"${row['total_amount']:.2f}"
            self.tree.insert("", "end", values=(
                row['reservation_id'],
                row['fullname'],
                row['email'],
                row['room_number'],
                row['room_type'],
                row['check_in_date'],
                row['check_out_date'],
                formatted_amount,
                row['status']
            ))

    def update_estimated_total(self):
        room_selection = self.room_combo.get()
        check_in_val = self.check_in_ent.get().strip()
        check_out_val = self.check_out_ent.get().strip()
        
        self.days_lbl.configure(text="Nights: 0")
        self.total_cost_lbl.configure(text="Estimated Total: $0.00")
        
        if not room_selection or not check_in_val or not check_out_val:
            return
            
        try:
            in_date = datetime.strptime(check_in_val, "%Y-%m-%d").date()
            out_date = datetime.strptime(check_out_val, "%Y-%m-%d").date()
        except ValueError:
            return
            
        if out_date <= in_date:
            return
            
        nights = (out_date - in_date).days
        if room_selection not in self.room_map:
            return
        _, price_per_night = self.room_map[room_selection]
        total_estimated = nights * price_per_night
        
        self.days_lbl.configure(text=f"Nights: {nights}")
        self.total_cost_lbl.configure(text=f"Estimated Total: ${total_estimated:.2f}")
        return total_estimated

    def validate_inputs(self):
        guest_selection = self.guest_combo.get()
        room_selection = self.room_combo.get()
        check_in_val = self.check_in_ent.get().strip()
        check_out_val = self.check_out_ent.get().strip()
        
        if not guest_selection or guest_selection not in self.guest_map:
            messagebox.showerror("Validation Error", "Please select a valid guest profile.")
            return None
        if not room_selection or room_selection not in self.room_map:
            messagebox.showerror("Validation Error", "Please select a valid room assignment.")
            return None
            
        try:
            in_date = datetime.strptime(check_in_val, "%Y-%m-%d").date()
            out_date = datetime.strptime(check_out_val, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showerror("Validation Error", "Dates must be formatted as YYYY-MM-DD.")
            return None
            
        if out_date <= in_date:
            messagebox.showerror("Validation Error", "Check-out date must be strictly after check-in date.")
            return None
            
        guest_id = self.guest_map[guest_selection]
        room_id, price_per_night = self.room_map[room_selection]
        nights = (out_date - in_date).days
        total_amount = nights * price_per_night
        
        return {
            'guest_id': guest_id,
            'room_id': room_id,
            'check_in': in_date,
            'check_out': out_date,
            'total_amount': total_amount
        }

    def create_booking(self):
        data = self.validate_inputs()
        if not data:
            return
            
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.create_booking(
                guest_id=data['guest_id'],
                room_id=data['room_id'],
                check_in=data['check_in'],
                check_out=data['check_out'],
                total_amount=data['total_amount'],
                status='Requested'
            )
            messagebox.showinfo("Success", "Booking created successfully!")
            self.reset_form()
            self.load_active_data()
        except Exception as err:
            messagebox.showerror("Booking Failure", f"Failed to record booking. Transaction rolled back.\n\nError: {err}")

    def update_booking(self):
        if not self.selected_reservation_id:
            return
            
        data = self.validate_inputs()
        if not data:
            return
            
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.update_booking(
                reservation_id=self.selected_reservation_id,
                guest_id=data['guest_id'],
                room_id=data['room_id'],
                check_in=data['check_in'],
                check_out=data['check_out'],
                total_amount=data['total_amount']
            )
            messagebox.showinfo("Success", "Booking updated successfully!")
            self.reset_form()
            self.load_active_data()
        except Exception as err:
            messagebox.showerror("Update Failure", f"Failed to update booking. Transaction rolled back.\n\nError: {err}")

    def delete_booking(self):
        if self.user_role != 'Admin':
            messagebox.showerror("Access Denied", "Only administrators ('Admin' role) have credentials to permanently cancel reservations.")
            return
            
        if not self.selected_reservation_id:
            return
            
        confirm = messagebox.askyesno(
            "Confirm Cancellation", 
            "Are you sure you want to cancel this booking?\n"
            "This will set the reservation status to 'Cancelled' and release the room."
        )
        if not confirm:
            return
            
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.cancel_reservation(self.selected_reservation_id)
            messagebox.showinfo("Success", "Booking cancelled successfully and room released.")
            self.reset_form()
            self.load_active_data()
        except Exception as err:
            messagebox.showerror("Cancellation Failure", f"Transaction aborted. Error occurred:\n\n{err}")

    def on_row_selected(self, event):
        selected = self.tree.selection()
        if not selected:
            return
            
        row_values = self.tree.item(selected[0], 'values')
        self.selected_reservation_id = row_values[0]
        
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            record = res_repo.get_reservation_by_id(self.selected_reservation_id)
            
            if record:
                self.refresh_rooms_list(include_room_id=record['room_id'])
                
                guest_display = f"{record['fullname']} ({record['email']}) [ID: {record['guest_id']}]"
                self.guest_combo.set(guest_display)
                
                room_display = f"Room {record['room_number']} - {record['room_type']} (${record['price_per_night']}/night) (Currently Selected) [ID: {record['room_id']}]"
                self.room_combo.set(room_display)
                
                self.check_in_var.set(str(record['check_in_date']))
                self.check_out_var.set(str(record['check_out_date']))
                
                self.update_estimated_total()
                
                self.btn_add.configure(state="disabled")
                
                res_status = record['status']
                if res_status in ('Requested', 'Paid'):
                    self.btn_checkin.configure(state="normal")
                    self.btn_checkout.configure(state="disabled")
                    self.btn_update.configure(state="normal")
                    self.btn_delete.configure(state="normal")
                elif res_status == 'CheckedIn':
                    self.btn_checkin.configure(state="disabled")
                    self.btn_checkout.configure(state="normal")
                    self.btn_update.configure(state="disabled")
                    self.btn_delete.configure(state="disabled")
                else: # CheckedOut or Cancelled
                    self.btn_checkin.configure(state="disabled")
                    self.btn_checkout.configure(state="disabled")
                    self.btn_update.configure(state="disabled")
                    self.btn_delete.configure(state="disabled")
                
        except Exception as err:
            print(f"Error loading reservation details: {err}")

    def filter_reservations(self, event=None):
        search_query = self.search_ent.get().strip()
        if not search_query:
            self.refresh_treeview()
            return
            
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            results = res_repo.search_reservations(search_query)
            self.refresh_treeview(results)
        except Exception as err:
            print(f"Search failure: {err}")

    def reset_form(self):
        self.selected_reservation_id = None
        self.guest_combo.set("")
        self.room_combo.set("")
        self.check_in_var.set(datetime.today().strftime("%Y-%m-%d"))
        self.check_out_var.set("")
        self.days_lbl.configure(text="Nights: 0")
        self.total_cost_lbl.configure(text="Estimated Total: $0.00")
        
        self.btn_add.configure(state="normal")
        self.btn_update.configure(state="disabled")
        self.btn_delete.configure(state="disabled")
        self.btn_checkin.configure(state="disabled")
        self.btn_checkout.configure(state="disabled")
        
        self.refresh_rooms_list()
        self.tree.selection_remove(self.tree.selection())

    def open_new_guest_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Create Guest Profile")
        dialog.geometry("380x450")
        dialog.resizable(False, False)
        dialog.grab_set()
        
        frame = ctk.CTkFrame(dialog, corner_radius=12)
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        title_lbl = ctk.CTkLabel(frame, text="New Guest Profile", font=("Segoe UI", 14, "bold"))
        title_lbl.pack(anchor="w", padx=20, pady=(20, 15))
        
        lbl_name = ctk.CTkLabel(frame, text="Full Name *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_name.pack(fill="x", padx=20, pady=(0, 2))
        ent_name = ctk.CTkEntry(frame, placeholder_text="Enter full name")
        ent_name.pack(fill="x", padx=20, pady=(0, 10))
        ent_name.focus()
        
        lbl_email = ctk.CTkLabel(frame, text="Email Address *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_email.pack(fill="x", padx=20, pady=(0, 2))
        ent_email = ctk.CTkEntry(frame, placeholder_text="Enter email address")
        ent_email.pack(fill="x", padx=20, pady=(0, 10))
        
        lbl_phone = ctk.CTkLabel(frame, text="Phone Number *", font=("Segoe UI", 10, "bold"), anchor="w")
        lbl_phone.pack(fill="x", padx=20, pady=(0, 2))
        ent_phone = ctk.CTkEntry(frame, placeholder_text="Enter phone number")
        ent_phone.pack(fill="x", padx=20, pady=(0, 20))
        
        def save_guest():
            name = ent_name.get().strip()
            email = ent_email.get().strip()
            phone = ent_phone.get().strip()
            
            if not name or not email or not phone:
                messagebox.showerror("Validation Error", "All fields are required.", parent=dialog)
                return
                
            if not all(c.isalpha() or c.isspace() for c in name) or len(name) < 2:
                messagebox.showerror("Validation Error", "Full Name must contain only letters and spaces.", parent=dialog)
                return

            if "@" not in email or "." not in email or email.count("@") != 1 or email.startswith("@") or email.endswith("@") or email.endswith("."):
                messagebox.showerror("Validation Error", "Please provide a valid email format.", parent=dialog)
                return

            if not all(c.isdigit() or c in "+-() " for c in phone) or len(phone) < 7:
                messagebox.showerror("Validation Error", "Phone number must be >= 7 characters (digits and +-() ).", parent=dialog)
                return
                
            from repository import GuestRepository
            guest_repo = GuestRepository(self.db_conn)
            try:
                new_id = guest_repo.add_guest(name, email, phone)
                messagebox.showinfo("Success", "Guest registered successfully!", parent=dialog)
                self.refresh_guests_list()
                
                display_val = f"{name} ({email}) [ID: {new_id}]"
                self.guest_combo.set(display_val)
                dialog.destroy()
            except mysql.connector.Error as err:
                if err.errno == 1062:
                    messagebox.showerror("Registration Failure", "A guest with this email address already exists.", parent=dialog)
                else:
                    messagebox.showerror("Registration Failure", f"Database error: {err}", parent=dialog)
            except Exception as err:
                messagebox.showerror("Registration Failure", f"Error: {err}", parent=dialog)
                    
        btn_save = ctk.CTkButton(frame, text="Register Guest", font=("Segoe UI", 11, "bold"), fg_color="#10b981", hover_color="#059669", command=save_guest)
        btn_save.pack(fill="x", padx=20, pady=(0, 20))

    def set_room_occupied(self):
        if not self.selected_reservation_id:
            return
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.checkin_reservation(self.selected_reservation_id)
            messagebox.showinfo("Success", "Room status successfully updated to 'Occupied' (Checked In).")
            self.reset_form()
            self.load_active_data()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update room status: {e}")

    def set_room_available(self):
        if not self.selected_reservation_id:
            return
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.checkout_reservation(self.selected_reservation_id)
            messagebox.showinfo("Success", "Room status successfully updated to 'Available' (Checked Out).")
            self.reset_form()
            self.load_active_data()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update room status: {e}")
