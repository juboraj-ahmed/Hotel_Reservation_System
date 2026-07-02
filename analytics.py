# analytics.py
import csv
import threading
from datetime import datetime
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class LoadingOverlay(ctk.CTkFrame):
    """
    A CustomTkinter visual frame that overlays the parent widget, displaying
    a revolving clock emoji spinner to indicate background thread task activity.
    """
    def __init__(self, parent, message="Processing request..."):
        super().__init__(parent, fg_color=("#f1f5f9", "#0f172a"))
        self.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Center card container
        card = ctk.CTkFrame(self, corner_radius=12)
        card.place(relx=0.5, rely=0.5, anchor="center")
        
        self.lbl_spinner = ctk.CTkLabel(card, text="🕐", font=("Segoe UI", 32))
        self.lbl_spinner.pack(padx=40, pady=(25, 5))
        
        self.lbl_message = ctk.CTkLabel(card, text=message, font=("Segoe UI", 12, "bold"))
        self.lbl_message.pack(padx=40, pady=(0, 25))
        
        self.clocks = ["🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚", "🕛"]
        self.is_active = True
        self.rotate_spinner()

    def rotate_spinner(self):
        if not self.is_active:
            return
        current_text = self.lbl_spinner.cget("text")
        try:
            idx = self.clocks.index(current_text)
            next_char = self.clocks[(idx + 1) % len(self.clocks)]
        except ValueError:
            next_char = self.clocks[0]
            
        self.lbl_spinner.configure(text=next_char)
        self.after(100, self.rotate_spinner)

    def dismiss(self):
        self.is_active = False
        self.place_forget()
        self.destroy()

class AnalyticsTab(ctk.CTkFrame):
    def __init__(self, parent, db_conn, user_role=None):
        super().__init__(parent, fg_color="transparent")
        self.db_conn = db_conn
        self.user_role = user_role
        
        # Initialize repository structures
        from repository import RoomRepository, ReservationRepository
        self.room_repo = RoomRepository(db_conn)
        self.reservation_repo = ReservationRepository(db_conn)
        
        self.build_ui()

    def build_ui(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        
        # Stats summary top panel
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 15))
        stats_frame.columnconfigure((0, 1, 2, 3, 4), weight=1)
        
        # Revenue Card
        self.card_rev = ctk.CTkFrame(stats_frame, corner_radius=12)
        self.card_rev.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        ctk.CTkLabel(self.card_rev, text="💰 TOTAL BOOKING REVENUE", font=("Segoe UI", 9, "bold"), text_color="#64748b").pack(anchor="w", padx=15, pady=(15, 2))
        self.val_rev = ctk.CTkLabel(self.card_rev, text="$0.00", font=("Segoe UI", 18, "bold"), text_color="#4f46e5")
        self.val_rev.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Pending Reservations Card
        self.card_count = ctk.CTkFrame(stats_frame, corner_radius=12)
        self.card_count.grid(row=0, column=1, padx=5, sticky="ew")
        ctk.CTkLabel(self.card_count, text="⏳ PENDING RESERVATIONS", font=("Segoe UI", 9, "bold"), text_color="#64748b").pack(anchor="w", padx=15, pady=(15, 2))
        self.val_count = ctk.CTkLabel(self.card_count, text="0", font=("Segoe UI", 18, "bold"), text_color="#4f46e5")
        self.val_count.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Active Check-ins Card
        self.card_occ = ctk.CTkFrame(stats_frame, corner_radius=12)
        self.card_occ.grid(row=0, column=2, padx=5, sticky="ew")
        ctk.CTkLabel(self.card_occ, text="🔑 ACTIVE CHECK-INS", font=("Segoe UI", 9, "bold"), text_color="#64748b").pack(anchor="w", padx=15, pady=(15, 2))
        self.val_occ = ctk.CTkLabel(self.card_occ, text="0", font=("Segoe UI", 18, "bold"), text_color="#4f46e5")
        self.val_occ.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Avg Booking Value Card
        self.card_avg = ctk.CTkFrame(stats_frame, corner_radius=12)
        self.card_avg.grid(row=0, column=3, padx=5, sticky="ew")
        ctk.CTkLabel(self.card_avg, text="🎟️ AVERAGE BOOKING VALUE", font=("Segoe UI", 9, "bold"), text_color="#64748b").pack(anchor="w", padx=15, pady=(15, 2))
        self.val_avg = ctk.CTkLabel(self.card_avg, text="$0.00", font=("Segoe UI", 18, "bold"), text_color="#4f46e5")
        self.val_avg.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Avg Room Rate Card
        self.card_rate = ctk.CTkFrame(stats_frame, corner_radius=12)
        self.card_rate.grid(row=0, column=4, padx=(5, 0), sticky="ew")
        ctk.CTkLabel(self.card_rate, text="🏷️ AVERAGE BASE ROOM RATE", font=("Segoe UI", 9, "bold"), text_color="#64748b").pack(anchor="w", padx=15, pady=(15, 2))
        self.val_rate = ctk.CTkLabel(self.card_rate, text="$0.00", font=("Segoe UI", 18, "bold"), text_color="#4f46e5")
        self.val_rate.pack(anchor="w", padx=15, pady=(0, 15))

        # Bottom left: Reporting controls
        rep_panel = ctk.CTkFrame(self, corner_radius=12)
        rep_panel.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        
        rep_title = ctk.CTkLabel(rep_panel, text="Aggregated Performance Reports", font=("Segoe UI", 14, "bold"))
        rep_title.pack(anchor="w", padx=20, pady=(20, 10))
        
        rep_desc = ctk.CTkLabel(
            rep_panel, 
            text="Generate and download structural database metrics summarizing hotel room type sales, "
                 "occupancy allocations, and financial billing logs directly in comma-separated tabular CSV format.",
            font=("Segoe UI", 10),
            text_color="#64748b",
            justify="left", 
            wraplength=420
        )
        rep_desc.pack(anchor="w", padx=20, pady=(0, 25))
        
        btn_calc = ctk.CTkButton(rep_panel, text="🔄 Recalculate Metrics", font=("Segoe UI", 11, "bold"), command=self.run_aggregation_queries)
        btn_calc.pack(fill="x", padx=20, pady=(0, 10))
        
        btn_export = ctk.CTkButton(rep_panel, text="📥 Export Report to CSV", font=("Segoe UI", 11, "bold"), fg_color="#10b981", hover_color="#059669", command=self.export_csv_report)
        btn_export.pack(fill="x", padx=20, pady=(0, 20))
        
        if self.user_role == 'Admin':
            btn_audit = ctk.CTkButton(
                rep_panel, 
                text="🛡️ System Audit Log", 
                fg_color="transparent", 
                border_width=1, 
                border_color="#64748b", 
                text_color="#64748b", 
                font=("Segoe UI", 11, "bold"),
                command=self.launch_audit_log
            )
            btn_audit.pack(fill="x", padx=20, pady=(0, 20))
        
        # Bottom right: Visual charts launcher
        vis_panel = ctk.CTkFrame(self, corner_radius=12)
        vis_panel.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        
        vis_title = ctk.CTkLabel(vis_panel, text="Data Visualization & Analytics", font=("Segoe UI", 14, "bold"))
        vis_title.pack(anchor="w", padx=20, pady=(20, 10))
        
        vis_desc = ctk.CTkLabel(
            vis_panel, 
            text="Launch the Matplotlib visual suite to generate real-time metrics showing total room revenue "
                 "distribution across distinct room configurations, alongside availability ratios.",
            font=("Segoe UI", 10),
            text_color="#64748b",
            justify="left", 
            wraplength=420
        )
        vis_desc.pack(anchor="w", padx=20, pady=(0, 25))
        
        btn_charts = ctk.CTkButton(vis_panel, text="📈 Launch Visual Analytics Suite", font=("Segoe UI", 11, "bold"), command=self.launch_visual_charts)
        btn_charts.pack(fill="x", padx=20, pady=(0, 20))
        
        self.run_aggregation_queries()

    def run_async_task(self, task_target, callback, message="Processing request..."):
        """
        Launches a background thread to execute task_target.
        Shows a LoadingOverlay during execution, and calls callback(result) on the main thread upon completion.
        """
        overlay = LoadingOverlay(self, message=message)
        
        def worker():
            try:
                result = task_target()
                self.after(0, lambda: self._on_task_complete(overlay, callback, result, None))
            except Exception as e:
                import traceback
                traceback.print_exc()
                err_val = e
                self.after(0, lambda: self._on_task_complete(overlay, callback, None, err_val))
                 
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def _on_task_complete(self, overlay, callback, result, error):
        overlay.dismiss()
        if error:
            messagebox.showerror("Error", f"An error occurred: {error}")
        elif callback:
            callback(result)

    def run_aggregation_queries(self):
        if not self.db_conn:
            return
            
        def db_worker():
            from db_connection import get_db_connection
            conn = get_db_connection()
            if not conn:
                raise Exception("Could not establish database connection.")
            try:
                from repository import RoomRepository, ReservationRepository
                room_repo = RoomRepository(conn)
                res_repo = ReservationRepository(conn)
                metrics = res_repo.get_dashboard_metrics()
                avg_rate = room_repo.get_room_rate_avg()
                return {
                    'revenue': float(metrics['revenue']) if metrics['revenue'] is not None else 0.0,
                    'pending_count': metrics['pending_count'] if metrics['pending_count'] is not None else 0,
                    'active_checkins': metrics['active_checkins'] if metrics['active_checkins'] is not None else 0,
                    'val_avg': float(metrics['val_avg']) if metrics['val_avg'] is not None else 0.0,
                    'rate_avg': avg_rate
                }
            finally:
                conn.close()
            
        def update_ui(data):
            self.val_rev.configure(text=f"${data['revenue']:,.2f}")
            self.val_count.configure(text=f"{data['pending_count']}")
            self.val_occ.configure(text=f"{data['active_checkins']}")
            self.val_avg.configure(text=f"${data['val_avg']:,.2f}")
            self.val_rate.configure(text=f"${data['rate_avg']:,.2f}")
            
        self.run_async_task(db_worker, update_ui, "Recalculating Metrics...")

    def export_csv_report(self):
        if not self.db_conn:
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="hotel_revenue_report.csv",
            title="Export Hotel Performance Report"
        )
        if not file_path:
            return
            
        def db_worker():
            from db_connection import get_db_connection
            conn = get_db_connection()
            if not conn:
                raise Exception("Could not establish database connection.")
            try:
                from repository import RoomRepository, ReservationRepository
                room_repo = RoomRepository(conn)
                res_repo = ReservationRepository(conn)
                
                metrics = res_repo.get_dashboard_metrics()
                audit = res_repo.get_audit_metrics()
                room_avg = room_repo.get_room_rate_avg()
                room_type_stats = res_repo.get_room_type_revenue()
                reservation_details = res_repo.get_chronological_ledger()
                
                with open(file_path, mode="w", newline="", encoding="utf-8") as csv_file:
                    writer = csv.writer(csv_file)
                    
                    # 1. THE HEADER MATRIX
                    writer.writerow(["GRAND HORIZON HOTEL - OPERATIONS & REVENUE LEDGER"])
                    writer.writerow([f"Report Compiled At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
                    writer.writerow([])
                    
                    # 2. SECTION I — FINANCIAL KPI SUMMARY
                    writer.writerow(["I. EXECUTIVE METRICS SUMMARY"])
                    kpi_headers = ["Total Volumes Booked", "Gross Realized Revenue ($)", "Average Ticket Size ($)", "Average Nightly Room Rate ($)"]
                    writer.writerow(kpi_headers)
                    
                    vol_booked = audit['total_bookings'] if audit['total_bookings'] is not None else 0
                    gross_rev = float(metrics['revenue']) if metrics['revenue'] is not None else 0.0
                    avg_ticket = float(metrics['val_avg']) if metrics['val_avg'] is not None else 0.0
                    avg_rate = float(room_avg)
                    
                    kpi_values = [
                        vol_booked,
                        f"{gross_rev:.2f}",
                        f"{avg_ticket:.2f}",
                        f"{avg_rate:.2f}"
                    ]
                    writer.writerow(kpi_values)
                    writer.writerow(["=" * len(h) for h in kpi_headers])
                    
                    # 3. SECTION II — REVENUE SHARE BY GRADE CATEGORY
                    writer.writerow([])
                    writer.writerow(["II. SEGMENT PERFORMANCE BY ROOM GRADE"])
                    segment_headers = ["Room Type Class", "Total Units Reserved", "Total Segment Income Generated ($)"]
                    writer.writerow(segment_headers)
                    
                    # Alphabetically sort the room categories
                    sorted_room_type_stats = sorted(room_type_stats, key=lambda x: x['room_type'])
                    for row in sorted_room_type_stats:
                        writer.writerow([
                            row['room_type'],
                            row['booking_count'],
                            f"{float(row['type_revenue']):.2f}"
                        ])
                    
                    # 4. SECTION III — CHRONOLOGICAL DATA TRANSACTION LEDGER
                    writer.writerow([])
                    writer.writerow(["III. COMPREHENSIVE TRANSACTION LIFECYCLE LEDGER"])
                    ledger_headers = [
                        "Reservation ID", "Guest Full Name", "Contact Email Address", 
                        "Room Number", "Room Configuration", "Arrival Date", 
                        "Departure Date", "Total Billing Amount ($)", "Active Lifecycle Status"
                    ]
                    writer.writerow(ledger_headers)
                    
                    for row in reservation_details:
                        in_date = row['check_in_date']
                        out_date = row['check_out_date']
                        
                        in_date_str = in_date.strftime("%Y-%m-%d") if hasattr(in_date, "strftime") else str(in_date)
                        out_date_str = out_date.strftime("%Y-%m-%d") if hasattr(out_date, "strftime") else str(out_date)
                        
                        writer.writerow([
                            row['reservation_id'],
                            row['fullname'],
                            row['email'],
                            row['room_number'],
                            row['room_type'],
                            f'="{in_date_str}"',
                            f'="{out_date_str}"',
                            f"{float(row['total_amount']):.2f}",
                            row['status']
                        ])
            finally:
                conn.close()
            return file_path
            
        def on_complete(result_path):
            messagebox.showinfo("Success", f"Operations & Revenue Ledger successfully exported to:\n{result_path}")
            
        self.run_async_task(db_worker, on_complete, "Exporting CSV Report...")

    def launch_visual_charts(self):
        # Bulletproof closure of all Matplotlib plots before painting new charts
        plt.close('all')
        if not self.db_conn:
            return
            
        def db_worker():
            from db_connection import get_db_connection
            conn = get_db_connection()
            if not conn:
                raise Exception("Could not establish database connection.")
            try:
                from repository import RoomRepository, ReservationRepository
                room_repo = RoomRepository(conn)
                res_repo = ReservationRepository(conn)
                revenue_data = res_repo.get_visual_room_revenue()
                occupancy_data = room_repo.get_room_status_counts()
                return {
                    'revenue_data': revenue_data,
                    'occupancy_data': occupancy_data
                }
            finally:
                conn.close()
            
        def draw_charts(data):
            revenue_data = data['revenue_data']
            occupancy_data = data['occupancy_data']
            
            popup = ctk.CTkToplevel(self)
            popup.title("Visual Data Analytics Dashboard")
            popup.geometry("1000x600")
            popup.minsize(900, 500)
            popup.grab_set()
            
            lbl_head = ctk.CTkLabel(
                popup, 
                text="Interactive Operations & Performance Charts", 
                font=("Segoe UI", 14, "bold")
            )
            lbl_head.pack(pady=10)
            
            canvas_frame = ctk.CTkFrame(popup, fg_color="transparent")
            canvas_frame.pack(fill="both", expand=True, padx=20, pady=10)
            
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.5, 4), facecolor="#2c2c2c" if ctk.get_appearance_mode() == "Dark" else "#ffffff")
            
            # Color configurations depending on light/dark theme
            is_dark = ctk.get_appearance_mode() == "Dark"
            text_color = "#ffffff" if is_dark else "#0f172a"
            grid_color = "#475569" if is_dark else "#e2e8f0"
            
            # Revenue bar chart
            room_types = [row['room_type'] for row in revenue_data]
            revenues = [float(row['revenue']) for row in revenue_data]
            
            if room_types:
                bars = ax1.bar(room_types, revenues, color="#4f46e5", edgecolor="#4338ca", width=0.5)
                ax1.set_title("Revenue Generated by Room Type", fontsize=11, fontweight="bold", pad=12, color=text_color)
                ax1.set_xlabel("Room Configuration", fontsize=9, color=text_color)
                ax1.set_ylabel("Revenue ($)", fontsize=9, color=text_color)
                ax1.tick_params(axis="both", labelsize=8, labelcolor=text_color)
                ax1.grid(axis='y', linestyle='--', alpha=0.5, color=grid_color)
                
                for bar in bars:
                    height = bar.get_height()
                    ax1.annotate(f"${height:,.0f}",
                                xy=(bar.get_x() + bar.get_width() / 2, height),
                                xytext=(0, 3),
                                textcoords="offset points",
                                ha='center', va='bottom', fontsize=8, color=text_color)
            else:
                ax1.text(0.5, 0.5, "No Revenue Data Available", ha="center", va="center", color=text_color)
                ax1.set_title("Revenue Generated by Room Type", fontsize=11, fontweight="bold", color=text_color)
                
            # Room status pie chart
            statuses = [row['status'] for row in occupancy_data]
            counts = [row['count'] for row in occupancy_data]
            
            if statuses:
                colors = ["#22c55e", "#ef4444"] if statuses[0] == "Available" else ["#ef4444", "#22c55e"]
                if len(statuses) == 1:
                    colors = ["#22c55e"] if statuses[0] == "Available" else ["#ef4444"]
                    
                ax2.pie(
                    counts, 
                    labels=statuses, 
                    autopct='%1.1f%%', 
                    startangle=90, 
                    colors=colors,
                    textprops={'fontsize': 9, 'color': text_color, 'fontweight': 'bold'},
                    wedgeprops={'edgecolor': '#2c2c2c' if is_dark else '#ffffff', 'linewidth': 2}
                )
                ax2.set_title("Room Status Distribution", fontsize=11, fontweight="bold", pad=12, color=text_color)
            else:
                ax2.text(0.5, 0.5, "No Room Inventory Data Available", ha="center", va="center", color=text_color)
                ax2.set_title("Room Status Distribution", fontsize=11, fontweight="bold", color=text_color)
                
            fig.tight_layout()
            
            canvas = FigureCanvasTkAgg(fig, master=canvas_frame)
            canvas.draw()
            canvas_widget = canvas.get_tk_widget()
            canvas_widget.pack(fill="both", expand=True)
            
            def on_resize(event):
                w_in = event.width / fig.dpi
                h_in = event.height / fig.dpi
                if w_in > 1.0 and h_in > 1.0:
                    try:
                        fig.set_size_inches(w_in, h_in)
                        fig.tight_layout()
                        canvas.draw_idle()
                    except Exception:
                        pass
                
            canvas_frame.bind("<Configure>", on_resize)
            
            def on_popup_close():
                plt.close(fig)
                popup.destroy()
                
            popup.protocol("WM_DELETE_WINDOW", on_popup_close)
            
        self.run_async_task(db_worker, draw_charts, "Loading Visualization Suite...")

    def launch_audit_log(self):
        if not self.db_conn:
            return
            
        def db_worker():
            from db_connection import get_db_connection
            conn = get_db_connection()
            if not conn:
                raise Exception("Could not establish database connection.")
            try:
                from repository import ReservationRepository
                res_repo = ReservationRepository(conn)
                metrics = res_repo.get_audit_metrics()
                groups = res_repo.get_audit_room_types()
                return {
                    'metrics': metrics,
                    'groups': groups
                }
            finally:
                conn.close()
            
        def draw_audit_ui(data):
            metrics = data['metrics']
            groups = data['groups']
            
            popup = ctk.CTkToplevel(self)
            popup.title("🛡️ System Operations Audit Log")
            popup.geometry("750x580")
            popup.minsize(650, 480)
            popup.grab_set()
            
            header_frame = ctk.CTkFrame(popup, corner_radius=0, height=80)
            header_frame.pack(fill="x")
            
            lbl_title = ctk.CTkLabel(
                header_frame, 
                text="SYSTEM OPERATIONS AUDIT LOG", 
                font=("Segoe UI", 14, "bold")
            )
            lbl_title.pack(anchor="w", padx=20, pady=(15, 2))
            
            lbl_subtitle = ctk.CTkLabel(
                header_frame, 
                text=f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Confidential - Internal Admin Review Only", 
                font=("Segoe UI", 9, "italic"),
                text_color="#94a3b8"
            )
            lbl_subtitle.pack(anchor="w", padx=20, pady=(0, 15))
            
            cards_frame = ctk.CTkFrame(popup, fg_color="transparent")
            cards_frame.pack(fill="x", padx=15, pady=15)
            
            for col_idx in range(4):
                cards_frame.columnconfigure(col_idx, weight=1)
                
            def create_metric_card(parent, col, title, value):
                card = ctk.CTkFrame(parent, corner_radius=10)
                card.grid(row=0, column=col, padx=5, sticky="nsew")
                lbl_t = ctk.CTkLabel(card, text=title, font=("Segoe UI", 8, "bold"), text_color="#64748b")
                lbl_t.pack(anchor="center", padx=10, pady=(10, 2))
                lbl_v = ctk.CTkLabel(card, text=value, font=("Segoe UI", 11, "bold"), text_color="#4f46e5")
                lbl_v.pack(anchor="center", padx=10, pady=(0, 10))
                
            create_metric_card(
                cards_frame, 
                0, 
                "TOTAL RESERVATIONS", 
                f"{metrics['total_bookings']}"
            )
            create_metric_card(
                cards_frame, 
                1, 
                "LIFETIME REVENUE", 
                f"${float(metrics['total_revenue']):,.2f}"
            )
            create_metric_card(
                cards_frame, 
                2, 
                "MAX TRANSACTION", 
                f"${float(metrics['max_transaction']):,.2f}"
            )
            create_metric_card(
                cards_frame, 
                3, 
                "AVG STAY LENGTH", 
                f"{float(metrics['avg_stay_length']):.1f} nights"
            )
            
            tree_frame = ctk.CTkFrame(popup, corner_radius=12)
            tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
            
            lbl_table_title = ctk.CTkLabel(
                tree_frame, 
                text="Performance Breakdown Grouped By Room Configuration", 
                font=("Segoe UI", 10, "bold")
            )
            lbl_table_title.pack(anchor="w", padx=20, pady=(15, 5))
            
            tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
            tree_scroll_y.pack(side="right", fill="y", pady=(0, 15))
            
            columns = ("type", "count", "avg_duration", "revenue")
            tree = ttk.Treeview(
                tree_frame, 
                columns=columns, 
                show="headings", 
                yscrollcommand=tree_scroll_y.set
            )
            tree.pack(fill="both", expand=True, padx=(20, 0), pady=(0, 15))
            tree_scroll_y.config(command=tree.yview)
            
            tree.heading("type", text="Room Configuration")
            tree.heading("count", text="Total Reservations")
            tree.heading("avg_duration", text="Average Stay Duration")
            tree.heading("revenue", text="Accumulated Revenue")
            
            tree.column("type", width=180, anchor="w")
            tree.column("count", width=130, anchor="center")
            tree.column("avg_duration", width=150, anchor="center")
            tree.column("revenue", width=150, anchor="e")
            
            for g in groups:
                tree.insert("", "end", values=(
                    g['room_type'],
                    g['booking_count'],
                    f"{float(g['avg_stay_duration']):.1f} nights",
                    f"${float(g['total_revenue']):,.2f}"
                ))
                
            footer_frame = ctk.CTkFrame(popup, fg_color="transparent")
            footer_frame.pack(fill="x", side="bottom", padx=15, pady=10)
            
            btn_close = ctk.CTkButton(footer_frame, text="Dismiss", font=("Segoe UI", 10, "bold"), command=popup.destroy)
            btn_close.pack(side="right")

        self.run_async_task(db_worker, draw_audit_ui, "Loading Operations Audit...")
