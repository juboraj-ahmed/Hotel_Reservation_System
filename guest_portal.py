# guest_portal.py
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from datetime import datetime

class GuestBookTab(ctk.CTkFrame):
    def __init__(self, parent, db_conn, guest_id):
        super().__init__(parent, fg_color="transparent")
        self.db_conn = db_conn
        self.guest_id = guest_id
        self.bookings_tab = None
        self.room_map = {}
        self.build_ui()

    def set_bookings_tab(self, bookings_tab):
        self.bookings_tab = bookings_tab

    def build_ui(self):
        self.columnconfigure(0, weight=2, minsize=380)
        self.columnconfigure(1, weight=3, minsize=550)
        self.rowconfigure(0, weight=1)

        # Left panel: Booking Request form
        left_card = ctk.CTkFrame(self, corner_radius=12)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)

        form_title = ctk.CTkLabel(left_card, text="Request Reservation", font=("Segoe UI", 14, "bold"))
        form_title.pack(anchor="w", padx=20, pady=(20, 15))

        ctk.CTkLabel(left_card, text="Check-In Date (YYYY-MM-DD) *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=20, pady=(0, 4))
        self.check_in_var = tk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
        self.check_in_ent = ctk.CTkEntry(left_card, textvariable=self.check_in_var)
        self.check_in_ent.pack(fill="x", padx=20, pady=(0, 12))
        self.check_in_ent.bind("<KeyRelease>", lambda e: self.update_estimated_total())

        ctk.CTkLabel(left_card, text="Check-Out Date (YYYY-MM-DD) *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=20, pady=(0, 4))
        self.check_out_var = tk.StringVar()
        self.check_out_ent = ctk.CTkEntry(left_card, textvariable=self.check_out_var)
        self.check_out_ent.pack(fill="x", padx=20, pady=(0, 12))
        self.check_out_ent.bind("<KeyRelease>", lambda e: self.update_estimated_total())

        ctk.CTkLabel(left_card, text="Room Type Filter", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=20, pady=(0, 4))
        self.type_filter_combo = ctk.CTkComboBox(
            left_card, 
            state="readonly", 
            values=[],
            command=lambda val: self.refresh_available_rooms()
        )
        self.type_filter_combo.pack(fill="x", padx=20, pady=(0, 15))

        # Calculation summary
        summary_frame = ctk.CTkFrame(left_card, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        summary_frame.pack(fill="x", padx=20, pady=(0, 20))

        summary_title = ctk.CTkLabel(summary_frame, text=" Price Calculation ", font=("Segoe UI", 10, "bold"), text_color="#4f46e5")
        summary_title.pack(anchor="w", padx=15, pady=(8, 2))

        self.days_lbl = ctk.CTkLabel(summary_frame, text="Nights: 0", font=("Segoe UI", 9, "bold"))
        self.days_lbl.pack(anchor="w", padx=15, pady=2)

        self.total_cost_lbl = ctk.CTkLabel(summary_frame, text="Estimated Total: $0.00", font=("Segoe UI", 11, "bold"), text_color="#4f46e5")
        self.total_cost_lbl.pack(anchor="w", padx=15, pady=(2, 8))

        self.btn_request = ctk.CTkButton(left_card, text="Submit Booking Request", font=("Segoe UI", 11, "bold"), fg_color="#10b981", hover_color="#059669", command=self.submit_booking_request)
        self.btn_request.pack(fill="x", padx=20, pady=(0, 20))

        # Right panel: available inventory Treeview
        right_panel = ctk.CTkFrame(self, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(0, weight=1)

        tree_card = ctk.CTkFrame(right_panel, corner_radius=12)
        tree_card.grid(row=0, column=0, sticky="nsew")
        tree_card.columnconfigure(0, weight=1)
        tree_card.rowconfigure(1, weight=1)

        list_title = ctk.CTkLabel(tree_card, text="Available Rooms", font=("Segoe UI", 12, "bold"))
        list_title.grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))

        tree_scroll_y = ttk.Scrollbar(tree_card, orient="vertical")
        tree_scroll_y.grid(row=1, column=1, sticky="ns", pady=(0, 15))

        tree_scroll_x = ttk.Scrollbar(tree_card, orient="horizontal")
        tree_scroll_x.grid(row=2, column=0, sticky="ew", padx=(15, 0), pady=(0, 15))

        columns = ("id", "room_number", "room_type", "price")
        self.tree = ttk.Treeview(tree_card, columns=columns, show="headings", yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(15, 0), pady=(0, 5))
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)

        self.tree.heading("id", text="Room ID")
        self.tree.heading("room_number", text="Room Number")
        self.tree.heading("room_type", text="Room Type")
        self.tree.heading("price", text="Price / Night")

        self.tree.column("id", width=70, minwidth=50, anchor="center")
        self.tree.column("room_number", width=120, minwidth=100, anchor="center")
        self.tree.column("room_type", width=150, minwidth=120, anchor="w")
        self.tree.column("price", width=120, minwidth=100, anchor="e")

        self.tree.bind("<<TreeviewSelect>>", lambda e: self.update_estimated_total())

    def load_active_data(self):
        if self.db_conn:
            self.db_conn.rollback()
        self.refresh_room_type_filter()
        self.refresh_available_rooms()

    def refresh_room_type_filter(self):
        if not self.db_conn:
            return
        from repository import RoomRepository
        room_repo = RoomRepository(self.db_conn)
        try:
            types = room_repo.get_room_types()
            self.type_filter_combo.configure(values=["All Types"] + types)
            self.type_filter_combo.set("All Types")
        except Exception as err:
            print(f"Error loading room types: {err}")

    def refresh_available_rooms(self):
        if not self.db_conn:
            return
        
        for item in self.tree.get_children():
            self.tree.delete(item)

        filter_type = self.type_filter_combo.get()
        from repository import RoomRepository
        room_repo = RoomRepository(self.db_conn)
        try:
            rows = room_repo.get_available_rooms(filter_type=filter_type)
            for row in rows:
                formatted_price = f"${row['price_per_night']:.2f}"
                self.tree.insert("", "end", values=(
                    row['room_id'],
                    row['room_number'],
                    row['room_type'],
                    formatted_price
                ))
        except Exception as err:
            print(f"Error listing available rooms: {err}")

    def update_estimated_total(self):
        selected = self.tree.selection()
        check_in_val = self.check_in_ent.get().strip()
        check_out_val = self.check_out_ent.get().strip()

        self.days_lbl.configure(text="Nights: 0")
        self.total_cost_lbl.configure(text="Estimated Total: $0.00")

        if not selected or not check_in_val or not check_out_val:
            return

        try:
            in_date = datetime.strptime(check_in_val, "%Y-%m-%d").date()
            out_date = datetime.strptime(check_out_val, "%Y-%m-%d").date()
        except ValueError:
            return

        if out_date <= in_date:
            return

        nights = (out_date - in_date).days
        row_values = self.tree.item(selected[0], 'values')
        price_str = row_values[3].replace("$", "")
        price_per_night = float(price_str)
        total_estimated = nights * price_per_night

        self.days_lbl.configure(text=f"Nights: {nights}")
        self.total_cost_lbl.configure(text=f"Estimated Total: ${total_estimated:.2f}")
        return total_estimated

    def submit_booking_request(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Validation Error", "Please select a room from the available rooms list.")
            return

        row_values = self.tree.item(selected[0], 'values')
        room_id = int(row_values[0])

        check_in_val = self.check_in_ent.get().strip()
        check_out_val = self.check_out_ent.get().strip()

        try:
            in_date = datetime.strptime(check_in_val, "%Y-%m-%d").date()
            out_date = datetime.strptime(check_out_val, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showerror("Validation Error", "Dates must be formatted as YYYY-MM-DD.")
            return

        if out_date <= in_date:
            messagebox.showerror("Validation Error", "Check-out date must be strictly after check-in date.")
            return

        if in_date < datetime.today().date():
            messagebox.showerror("Validation Error", "Check-in date cannot be in the past.")
            return

        nights = (out_date - in_date).days
        price_str = row_values[3].replace("$", "")
        price_per_night = float(price_str)
        total_amount = nights * price_per_night

        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.create_booking(
                guest_id=self.guest_id,
                room_id=room_id,
                check_in=in_date,
                check_out=out_date,
                total_amount=total_amount,
                status='Requested'
            )
            messagebox.showinfo("Success", "Booking request submitted successfully!")
            
            self.check_out_var.set("")
            self.days_lbl.configure(text="Nights: 0")
            self.total_cost_lbl.configure(text="Estimated Total: $0.00")
            self.refresh_available_rooms()

            if self.bookings_tab:
                self.bookings_tab.refresh_bookings()

        except Exception as err:
            messagebox.showerror("Database Error", f"Failed to request booking:\n{err}")


class GuestBookingsListTab(ctk.CTkFrame):
    def __init__(self, parent, db_conn, guest_id, room_booking_tab):
        super().__init__(parent, fg_color="transparent")
        self.db_conn = db_conn
        self.guest_id = guest_id
        self.room_booking_tab = room_booking_tab
        self.selected_reservation_id = None
        self.selected_room_id = None
        self.selected_total_amount = 0.0
        self.build_ui()

    def build_ui(self):
        self.rowconfigure(0, weight=3)
        self.rowconfigure(1, weight=2)
        self.columnconfigure(0, weight=1)

        tree_card = ctk.CTkFrame(self, corner_radius=12)
        tree_card.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        tree_card.columnconfigure(0, weight=1)
        tree_card.rowconfigure(1, weight=1)

        list_title = ctk.CTkLabel(tree_card, text="My Reservations & Bookings", font=("Segoe UI", 12, "bold"))
        list_title.grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))

        tree_scroll_y = ttk.Scrollbar(tree_card, orient="vertical")
        tree_scroll_y.grid(row=1, column=1, sticky="ns", pady=(0, 5))

        tree_scroll_x = ttk.Scrollbar(tree_card, orient="horizontal")
        tree_scroll_x.grid(row=2, column=0, sticky="ew", padx=(15, 0), pady=(0, 15))

        columns = ("id", "room", "type", "checkin", "checkout", "total", "status")
        self.tree = ttk.Treeview(tree_card, columns=columns, show="headings", yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(15, 0), pady=(0, 5))
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)

        self.tree.heading("id", text="Res ID")
        self.tree.heading("room", text="Room #")
        self.tree.heading("type", text="Room Type")
        self.tree.heading("checkin", text="Check-In")
        self.tree.heading("checkout", text="Check-Out")
        self.tree.heading("total", text="Total Price")
        self.tree.heading("status", text="Payment Status")

        self.tree.column("id", width=60, minwidth=50, anchor="center")
        self.tree.column("room", width=90, minwidth=80, anchor="center")
        self.tree.column("type", width=120, minwidth=100, anchor="center")
        self.tree.column("checkin", width=110, minwidth=100, anchor="center")
        self.tree.column("checkout", width=110, minwidth=100, anchor="center")
        self.tree.column("total", width=110, minwidth=100, anchor="e")
        self.tree.column("status", width=110, minwidth=100, anchor="center")

        self.tree.bind("<<TreeviewSelect>>", self.on_booking_select)

        self.actions_card = ctk.CTkFrame(self, corner_radius=12)
        self.actions_card.grid(row=1, column=0, sticky="nsew")
        
        self.details_title = ctk.CTkLabel(self.actions_card, text="Select a booking above to view options", font=("Segoe UI", 12, "bold"))
        self.details_title.pack(anchor="w", padx=20, pady=(15, 5))

        self.details_lbl = ctk.CTkLabel(self.actions_card, text="", font=("Segoe UI", 10), justify="left", anchor="w")
        self.details_lbl.pack(anchor="w", padx=20, pady=(0, 15))

        self.btn_frame = ctk.CTkFrame(self.actions_card, fg_color="transparent")
        self.btn_frame.pack(fill="x", padx=20, pady=(0, 15))

        self.btn_pay = ctk.CTkButton(self.btn_frame, text="💳 Pay Reservation Amount", fg_color="#10b981", hover_color="#059669", state="disabled", font=("Segoe UI", 10, "bold"), command=self.open_payment_dialog)
        self.btn_pay.pack(side="left", padx=(0, 10))

        self.btn_cancel = ctk.CTkButton(self.btn_frame, text="❌ Cancel Request", fg_color="#ef4444", hover_color="#dc2626", state="disabled", font=("Segoe UI", 10, "bold"), command=self.cancel_booking)
        self.btn_cancel.pack(side="left", padx=(0, 10))

        self.btn_invoice = ctk.CTkButton(self.btn_frame, text="📄 Download Invoice", fg_color="transparent", border_width=1, border_color="#64748b", text_color="#64748b", state="disabled", font=("Segoe UI", 10, "bold"), command=self.download_invoice)
        self.btn_invoice.pack(side="left")

    def refresh_bookings(self):
        if not self.db_conn:
            return
        
        self.selected_reservation_id = None
        self.selected_room_id = None
        self.details_title.configure(text="Select a booking above to view options")
        self.details_lbl.configure(text="")
        self.btn_pay.configure(state="disabled")
        self.btn_cancel.configure(state="disabled")
        self.btn_invoice.configure(state="disabled")

        for item in self.tree.get_children():
            self.tree.delete(item)

        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            rows = res_repo.get_reservations_by_guest(self.guest_id)
            for row in rows:
                formatted_amount = f"${row['total_amount']:.2f}"
                self.tree.insert("", "end", values=(
                    row['reservation_id'],
                    row['room_number'],
                    row['room_type'],
                    row['check_in_date'],
                    row['check_out_date'],
                    formatted_amount,
                    row['status']
                ))
        except Exception as err:
            print(f"Error loading guest reservations: {err}")

    def on_booking_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        row_values = self.tree.item(selected[0], 'values')
        self.selected_reservation_id = int(row_values[0])
        status = row_values[6]

        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res = res_repo.get_reservation_by_id(self.selected_reservation_id)
            if res:
                self.selected_room_id = res['room_id']
                self.selected_total_amount = float(res['total_amount'])
        except Exception as err:
            print(f"Error fetching reservation info: {err}")

        self.details_title.configure(text=f"Booking Details (ID: {self.selected_reservation_id})")

        if status == 'Requested':
            self.details_lbl.configure(
                text=f"Room: {row_values[1]} ({row_values[2]})\n"
                     f"Dates: {row_values[3]} to {row_values[4]}\n"
                     f"Amount Due: {row_values[5]}\n"
                     f"Status: Pending Payment. You can pay or cancel this request.",
                text_color=("#1a1a1a", "#dce4ee")
            )
            self.btn_pay.configure(state="normal")
            self.btn_cancel.configure(state="normal")
            self.btn_invoice.configure(state="disabled")
        elif status == 'Paid':
            self.details_lbl.configure(
                text=f"Room: {row_values[1]} ({row_values[2]})\n"
                     f"Dates: {row_values[3]} to {row_values[4]}\n"
                     f"Amount Paid: {row_values[5]}\n"
                     f"Status: Confirmed & Paid.\n"
                     f"🔒 Paid bookings are locked. Contact hotel staff for any changes.",
                text_color="#16a34a"
            )
            self.btn_pay.configure(state="disabled")
            self.btn_cancel.configure(state="disabled")
            self.btn_invoice.configure(state="normal")
        elif status == 'CheckedIn':
            self.details_lbl.configure(
                text=f"Room: {row_values[1]} ({row_values[2]})\n"
                     f"Dates: {row_values[3]} to {row_values[4]}\n"
                     f"Amount Paid: {row_values[5]}\n"
                     f"Status: Checked In.\n"
                     f"🔒 Active check-ins are locked. Contact hotel staff for checkout or changes.",
                text_color="#2563eb"
            )
            self.btn_pay.configure(state="disabled")
            self.btn_cancel.configure(state="disabled")
            self.btn_invoice.configure(state="normal")
        elif status == 'CheckedOut':
            self.details_lbl.configure(
                text=f"Room: {row_values[1]} ({row_values[2]})\n"
                     f"Dates: {row_values[3]} to {row_values[4]}\n"
                     f"Amount Paid: {row_values[5]}\n"
                     f"Status: Checked Out.\n"
                     f"🔒 Past bookings are locked.",
                text_color="#64748b"
            )
            self.btn_pay.configure(state="disabled")
            self.btn_cancel.configure(state="disabled")
            self.btn_invoice.configure(state="normal")
        else: # Cancelled
            self.details_lbl.configure(
                text=f"Room: {row_values[1]} ({row_values[2]})\n"
                     f"Dates: {row_values[3]} to {row_values[4]}\n"
                     f"Status: Cancelled.",
                text_color="#ef4444"
            )
            self.btn_pay.configure(state="disabled")
            self.btn_cancel.configure(state="disabled")
            self.btn_invoice.configure(state="disabled")

    def cancel_booking(self):
        if not self.selected_reservation_id or not self.selected_room_id:
            return

        confirm = messagebox.askyesno(
            "Confirm Cancellation",
            "Are you sure you want to cancel this booking request?\n"
            "This will set your booking status to 'Cancelled' and release the room."
        )
        if not confirm:
            return

        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            res_repo.cancel_reservation(self.selected_reservation_id)
            messagebox.showinfo("Success", "Booking request cancelled successfully.")
            self.refresh_bookings()
            if self.room_booking_tab:
                self.room_booking_tab.refresh_available_rooms()
        except Exception as err:
            messagebox.showerror("Cancellation Error", f"Failed to cancel booking: {err}")

    def open_payment_dialog(self):
        if not self.selected_reservation_id:
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Secure Checkout")
        dialog.geometry("380x430")
        dialog.resizable(False, False)
        dialog.grab_set()

        def show_error(title, message):
            dialog.grab_release()
            messagebox.showerror(title, message)
            if dialog.winfo_exists():
                dialog.grab_set()

        def show_info(title, message):
            dialog.grab_release()
            messagebox.showinfo(title, message)
            if dialog.winfo_exists():
                dialog.grab_set()

        frame = ctk.CTkFrame(dialog, corner_radius=12)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        title_lbl = ctk.CTkLabel(frame, text="Credit Card Payment", font=("Segoe UI", 14, "bold"))
        title_lbl.pack(anchor="w", padx=20, pady=(20, 5))

        amount_lbl = ctk.CTkLabel(frame, text=f"Total Amount Due: ${self.selected_total_amount:.2f}", font=("Segoe UI", 11, "bold"), text_color="#4f46e5")
        amount_lbl.pack(anchor="w", padx=20, pady=(0, 15))

        ctk.CTkLabel(frame, text="Card Number (16 digits) *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=20, pady=(0, 2))
        ent_card = ctk.CTkEntry(frame, placeholder_text="0000 0000 0000 0000")
        ent_card.pack(fill="x", padx=20, pady=(0, 10))
        ent_card.focus()

        ctk.CTkLabel(frame, text="Expiration Date (MM/YY or MM/YYYY) *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=20, pady=(0, 2))
        ent_expiry = ctk.CTkEntry(frame, placeholder_text="MM/YY")
        ent_expiry.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(frame, text="CVV (3 digits) *", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=20, pady=(0, 2))
        ent_cvv = ctk.CTkEntry(frame, show="*", placeholder_text="000")
        ent_cvv.pack(fill="x", padx=20, pady=(0, 20))

        def format_card(event):
            val = ent_card.get()
            cursor_pos = ent_card._entry.index(tk.INSERT)
            digits = "".join([c for c in val if c.isdigit()])[:16]
            
            formatted = ""
            for i, digit in enumerate(digits):
                if i > 0 and i % 4 == 0:
                    formatted += " "
                formatted += digit
                
            if val != formatted:
                ent_card.delete(0, tk.END)
                ent_card.insert(0, formatted)
                
                digits_before = len([c for c in val[:cursor_pos] if c.isdigit()])
                new_spaces = 0
                if digits_before > 0:
                    new_spaces = (digits_before - 1) // 4
                new_pos = digits_before + new_spaces
                ent_card._entry.icursor(new_pos)

        def format_expiry(event):
            val = ent_expiry.get()
            cursor_pos = ent_expiry._entry.index(tk.INSERT)
            digits = "".join([c for c in val if c.isdigit()])[:6]
            
            formatted = ""
            for i, digit in enumerate(digits):
                if i == 2:
                    formatted += "/"
                formatted += digit
                
            if val != formatted:
                ent_expiry.delete(0, tk.END)
                ent_expiry.insert(0, formatted)
                
                digits_before = len([c for c in val[:cursor_pos] if c.isdigit()])
                new_pos = digits_before
                if digits_before > 2:
                    new_pos += 1
                ent_expiry._entry.icursor(new_pos)

        def format_cvv(event):
            val = ent_cvv.get()
            digits = "".join([c for c in val if c.isdigit()])[:3]
            if val != digits:
                ent_cvv.delete(0, tk.END)
                ent_cvv.insert(0, digits)

        ent_card.bind("<KeyRelease>", format_card)
        ent_expiry.bind("<KeyRelease>", format_expiry)
        ent_cvv.bind("<KeyRelease>", format_cvv)

        def process_payment():
            card = ent_card.get().strip()
            expiry = ent_expiry.get().strip()
            cvv = ent_cvv.get().strip()

            if not card or not expiry or not cvv:
                show_error("Validation Error", "All payment fields are required.")
                return

            card_clean = card.replace(" ", "").replace("-", "")
            if not card_clean.isdigit() or len(card_clean) != 16:
                show_error("Validation Error", "Invalid card number. Must be 16 digits.")
                return

            if not cvv.isdigit() or len(cvv) != 3:
                show_error("Validation Error", "Invalid CVV. Must be a 3-digit number.")
                return

            if len(expiry) not in (5, 7) or '/' not in expiry:
                show_error("Validation Error", "Invalid expiration format. Use MM/YY or MM/YYYY.")
                return

            parts = expiry.split('/')
            try:
                month = int(parts[0])
                year = int(parts[1])
                if year > 999:
                    year = year % 100
                elif year > 99:
                    show_error("Validation Error", "Invalid expiration year.")
                    return
            except ValueError:
                show_error("Validation Error", "Invalid expiration date. Use digits.")
                return

            if month < 1 or month > 12:
                show_error("Validation Error", "Invalid expiration month. Must be 01-12.")
                return

            current_year = int(datetime.today().strftime("%y"))
            current_month = int(datetime.today().strftime("%m"))
            if year < current_year or (year == current_year and month < current_month):
                show_error("Validation Error", "Card is expired.")
                return

            from repository import ReservationRepository
            res_repo = ReservationRepository(self.db_conn)
            try:
                res_repo.pay_reservation(self.selected_reservation_id)
                show_info("Success", "Payment processed successfully! Your booking is now confirmed.")
                dialog.destroy()
                self.refresh_bookings()
            except Exception as err:
                show_error("Database Error", f"Payment transaction failed:\n{err}")

        btn_pay_submit = ctk.CTkButton(frame, text="🔒 Complete Payment", font=("Segoe UI", 11, "bold"), fg_color="#10b981", hover_color="#059669", command=process_payment)
        btn_pay_submit.pack(fill="x", padx=20, pady=(0, 20))

    def download_invoice(self):
        if not self.selected_reservation_id:
            return
            
        from repository import ReservationRepository
        res_repo = ReservationRepository(self.db_conn)
        try:
            record = res_repo.get_reservation_by_id(self.selected_reservation_id)
            if not record:
                messagebox.showerror("Error", "Reservation details not found.")
                return
                
            in_date = record['check_in_date']
            out_date = record['check_out_date']
            nights = (out_date - in_date).days
            price_per_night = float(record['price_per_night'])
            base_amount = float(record['total_amount'])
            tourism_tax = base_amount * 0.12
            grand_total = base_amount + tourism_tax
            
            invoice_text = (
                "========================================================\n"
                "                  GRAND HORIZON HOTEL                  \n"
                "               OFFICIAL DIGITAL INVOICE                \n"
                "========================================================\n\n"
                f" Invoice ID:              INV-{record['reservation_id']:06d}\n"
                f" Date Issued:             {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f" Payment Status:          {record['status'].upper()}\n"
                "========================================================\n"
                " I. GUEST ACCOUNT PROFILE\n"
                "========================================================\n"
                f"   Full Name:             {record['fullname']}\n"
                f"   Email Address:         {record['email']}\n"
                f"   Phone Number:          {record['phone']}\n"
                "========================================================\n"
                " II. RESERVATION TIMELINE AND CONFIGURATION\n"
                "========================================================\n"
                f"   Reservation ID:        {record['reservation_id']}\n"
                f"   Room Assigned:         Room {record['room_number']} ({record['room_type'].upper()})\n"
                f"   Check-In Date:         {in_date}\n"
                f"   Check-Out Date:        {out_date}\n"
                f"   Duration of Stay:      {nights} Nights\n"
                "========================================================\n"
                " III. FINANCIAL AUDIT & ITEMIZED STATEMENT\n"
                "========================================================\n"
                f"   Daily Room Rate:       ${price_per_night:.2f} / night\n"
                f"   Nights Reserved:       {nights}\n"
                "--------------------------------------------------------\n"
                f"   Itemized Sub-Total:    ${base_amount:.2f}\n"
                f"   Tourism Tax (12%):     ${tourism_tax:.2f}\n"
                "========================================================\n"
                f"   GRAND TOTAL DUE:       ${grand_total:.2f}\n"
                "========================================================\n"
                "        Thank you for staying at Grand Horizon!        \n"
                "========================================================\n"
            )
            
            filename = f"invoice_{record['reservation_id']}.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(invoice_text)
            messagebox.showinfo("Success", f"Invoice saved successfully as '{filename}' in the current working directory.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate invoice:\n{e}")
