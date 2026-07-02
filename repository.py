# repository.py
import mysql.connector

class UserRepository:
    """
    Handles all database interactions for the users table, including authentication,
    registration, and username/email availability checks.
    """
    def __init__(self, db_conn):
        self.db_conn = db_conn

    def check_username_exists(self, username):
        cursor = None
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("SELECT user_id FROM users WHERE username = %s", (username,))
            return cursor.fetchone() is not None
        finally:
            if cursor:
                cursor.close()

    def check_email_exists(self, email):
        cursor = None
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("SELECT guest_id FROM guests WHERE email = %s", (email,))
            return cursor.fetchone() is not None
        finally:
            if cursor:
                cursor.close()

    def register_guest_user(self, username, password_hash, fullname, email, phone):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor()
            
            # Insert auth user record
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'Guest')",
                (username, password_hash)
            )
            user_id = cursor.lastrowid
            
            # Insert corresponding guest profile linked to user account
            cursor.execute(
                "INSERT INTO guests (user_id, fullname, email, phone) VALUES (%s, %s, %s, %s)",
                (user_id, fullname, email, phone)
            )
            self.db_conn.commit()
            return user_id
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def get_guest_by_user_id(self, user_id):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute("SELECT guest_id, fullname FROM guests WHERE user_id = %s", (user_id,))
            return cursor.fetchone()
        finally:
            if cursor:
                cursor.close()

    def authenticate_user(self, username, password_hash):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT user_id, username, role FROM users WHERE username = %s AND password_hash = %s",
                (username, password_hash)
            )
            return cursor.fetchone()
        finally:
            if cursor:
                cursor.close()


class GuestRepository:
    """
    Handles all database operations for the guests table.
    """
    def __init__(self, db_conn):
        self.db_conn = db_conn

    def get_all_guests(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute("SELECT guest_id, fullname, email FROM guests ORDER BY fullname")
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def add_guest(self, name, email, phone):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor()
            query = "INSERT INTO guests (fullname, email, phone) VALUES (%s, %s, %s)"
            cursor.execute(query, (name, email, phone))
            self.db_conn.commit()
            return cursor.lastrowid
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()


class RoomRepository:
    """
    Handles all database operations for the rooms table.
    """
    def __init__(self, db_conn):
        self.db_conn = db_conn

    def get_room_types(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("SELECT DISTINCT room_type FROM rooms ORDER BY room_type")
            return [row[0] for row in cursor.fetchall()]
        finally:
            if cursor:
                cursor.close()

    def get_available_rooms(self, filter_type=None):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            if filter_type and filter_type != "All Types":
                query = "SELECT room_id, room_number, room_type, price_per_night FROM rooms WHERE status = 'Available' AND room_type = %s ORDER BY room_number"
                cursor.execute(query, (filter_type,))
            else:
                query = "SELECT room_id, room_number, room_type, price_per_night FROM rooms WHERE status = 'Available' ORDER BY room_number"
                cursor.execute(query)
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_rooms_for_booking(self, include_room_id=None):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            if include_room_id:
                query = "SELECT room_id, room_number, price_per_night, room_type FROM rooms WHERE status = 'Available' OR room_id = %s ORDER BY room_number"
                cursor.execute(query, (include_room_id,))
            else:
                query = "SELECT room_id, room_number, price_per_night, room_type FROM rooms WHERE status = 'Available' ORDER BY room_number"
                cursor.execute(query)
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_room_rate_avg(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute("SELECT AVG(price_per_night) as rate_avg FROM rooms")
            row = cursor.fetchone()
            return float(row['rate_avg']) if row and row['rate_avg'] is not None else 0.0
        finally:
            if cursor:
                cursor.close()

    def get_room_status_counts(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute("SELECT status, COUNT(*) as count FROM rooms GROUP BY status")
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()


class ReservationRepository:
    """
    Handles all database operations for the reservations table, incorporating
    concurrency locks (FOR UPDATE) and atomic transactions.
    """
    def __init__(self, db_conn):
        self.db_conn = db_conn

    def get_all_reservations(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT res.reservation_id, g.fullname, g.email, r.room_number, r.room_type, "
                "res.check_in_date, res.check_out_date, res.total_amount, res.status "
                "FROM reservations res "
                "JOIN guests g ON res.guest_id = g.guest_id "
                "JOIN rooms r ON res.room_id = r.room_id "
                "ORDER BY res.check_in_date DESC"
            )
            cursor.execute(query)
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_reservations_by_guest(self, guest_id):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT res.reservation_id, res.room_id, r.room_number, r.room_type, "
                "res.check_in_date, res.check_out_date, res.total_amount, res.status "
                "FROM reservations res "
                "JOIN rooms r ON res.room_id = r.room_id "
                "WHERE res.guest_id = %s "
                "ORDER BY res.check_in_date DESC"
            )
            cursor.execute(query, (guest_id,))
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_reservation_by_id(self, reservation_id):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT res.reservation_id, res.guest_id, res.room_id, res.check_in_date, "
                "res.check_out_date, res.total_amount, res.status, g.fullname, g.email, g.phone, "
                "r.room_number, r.room_type, r.price_per_night "
                "FROM reservations res "
                "JOIN guests g ON res.guest_id = g.guest_id "
                "JOIN rooms r ON res.room_id = r.room_id "
                "WHERE res.reservation_id = %s"
            )
            cursor.execute(query, (reservation_id,))
            return cursor.fetchone()
        finally:
            if cursor:
                cursor.close()

    def get_overlapping_bookings(self, room_id, in_date, out_date, exclude_res_id=None):
        cursor = None
        try:
            cursor = self.db_conn.cursor()
            if exclude_res_id:
                query = (
                    "SELECT COUNT(*) FROM reservations "
                    "WHERE room_id = %s AND status != 'Cancelled' "
                    "AND check_in_date < %s AND check_out_date > %s "
                    "AND reservation_id != %s"
                )
                cursor.execute(query, (room_id, out_date, in_date, exclude_res_id))
            else:
                query = (
                    "SELECT COUNT(*) FROM reservations "
                    "WHERE room_id = %s AND status != 'Cancelled' "
                    "AND check_in_date < %s AND check_out_date > %s"
                )
                cursor.execute(query, (room_id, out_date, in_date))
            return cursor.fetchone()[0]
        finally:
            if cursor:
                cursor.close()

    def create_booking(self, guest_id, room_id, check_in, check_out, total_amount, status='Requested'):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor()
            
            # Pessimistic row-level lock on the room record
            cursor.execute("SELECT status FROM rooms WHERE room_id = %s FOR UPDATE", (room_id,))
            room_status_row = cursor.fetchone()
            if not room_status_row or room_status_row[0] != 'Available':
                raise Exception("The selected room is no longer available.")
                
            # Double-booking checking
            overlap_query = (
                "SELECT COUNT(*) FROM reservations "
                "WHERE room_id = %s AND status != 'Cancelled' "
                "AND check_in_date < %s AND check_out_date > %s"
            )
            cursor.execute(overlap_query, (room_id, check_out, check_in))
            if cursor.fetchone()[0] > 0:
                raise Exception("Operational Conflict: This room unit has already been reserved for the specified dates.")
                
            insert_query = (
                "INSERT INTO reservations (guest_id, room_id, check_in_date, check_out_date, total_amount, status) "
                "VALUES (%s, %s, %s, %s, %s, %s)"
            )
            cursor.execute(insert_query, (guest_id, room_id, check_in, check_out, total_amount, status))
            self.db_conn.commit()
            return cursor.lastrowid
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def update_booking(self, reservation_id, guest_id, room_id, check_in, check_out, total_amount):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor(dictionary=True)
            
            # Lock reservation record
            cursor.execute("SELECT status, room_id FROM reservations WHERE reservation_id = %s FOR UPDATE", (reservation_id,))
            old_booking = cursor.fetchone()
            if not old_booking:
                raise Exception("Original reservation record not found.")
                
            if old_booking['status'] in ('CheckedIn', 'CheckedOut', 'Cancelled'):
                raise Exception("This reservation has already been checked in, checked out, or cancelled and cannot be modified.")
                
            old_room_id = old_booking['room_id']
            
            # Pessimistic lock on the target room record
            cursor.execute("SELECT status FROM rooms WHERE room_id = %s FOR UPDATE", (room_id,))
            room_status_row = cursor.fetchone()
            
            if old_room_id != room_id:
                if not room_status_row or room_status_row['status'] != 'Available':
                    raise Exception("The newly selected room is no longer available.")
            
            # Double-booking checking
            overlap_query = (
                "SELECT COUNT(*) as count FROM reservations "
                "WHERE room_id = %s AND status != 'Cancelled' "
                "AND check_in_date < %s AND check_out_date > %s "
                "AND reservation_id != %s"
            )
            cursor.execute(overlap_query, (room_id, check_out, check_in, reservation_id))
            if cursor.fetchone()['count'] > 0:
                raise Exception("Operational Conflict: This room unit has already been reserved for the specified dates.")
                
            update_query = (
                "UPDATE reservations SET guest_id = %s, room_id = %s, check_in_date = %s, "
                "check_out_date = %s, total_amount = %s WHERE reservation_id = %s"
            )
            cursor.execute(update_query, (guest_id, room_id, check_in, check_out, total_amount, reservation_id))
            self.db_conn.commit()
            return True
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def cancel_reservation(self, reservation_id):
        """
        Atomically cancels a reservation, releases the associated room status, and manages transaction rollback.
        """
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor(dictionary=True)
            
            # Pessimistic lock on the reservation
            cursor.execute("SELECT status, room_id FROM reservations WHERE reservation_id = %s FOR UPDATE", (reservation_id,))
            res = cursor.fetchone()
            if not res:
                raise Exception("Selected reservation no longer exists.")
                
            if res['status'] in ('CheckedIn', 'CheckedOut'):
                raise Exception("This reservation has already been checked in or checked out and cannot be cancelled.")
                
            room_id = res['room_id']
            # Atomic update of reservation status
            cursor.execute("UPDATE reservations SET status = 'Cancelled' WHERE reservation_id = %s", (reservation_id,))
            # Atomic release of the room to Available state
            cursor.execute("UPDATE rooms SET status = 'Available' WHERE room_id = %s", (room_id,))
            
            self.db_conn.commit()
            return True
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def pay_reservation(self, reservation_id):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor()
            
            # Pessimistic lock on reservation
            cursor.execute("SELECT status FROM reservations WHERE reservation_id = %s FOR UPDATE", (reservation_id,))
            status_row = cursor.fetchone()
            if not status_row:
                raise Exception("Reservation not found.")
            if status_row[0] != 'Requested':
                raise Exception("Only pending requests can be paid.")
                
            cursor.execute("UPDATE reservations SET status = 'Paid' WHERE reservation_id = %s", (reservation_id,))
            self.db_conn.commit()
            return True
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def checkin_reservation(self, reservation_id):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor(dictionary=True)
            
            # Pessimistic lock on reservation
            cursor.execute("SELECT room_id, status FROM reservations WHERE reservation_id = %s FOR UPDATE", (reservation_id,))
            res = cursor.fetchone()
            if not res:
                raise Exception("Selected reservation not found.")
                
            if res['status'] not in ('Requested', 'Paid'):
                raise Exception("Only reservations in 'Requested' or 'Paid' status can be checked in.")
                
            room_id = res['room_id']
            # Update room to Occupied
            cursor.execute("UPDATE rooms SET status = 'Occupied' WHERE room_id = %s", (room_id,))
            # Update reservation to CheckedIn
            cursor.execute("UPDATE reservations SET status = 'CheckedIn' WHERE reservation_id = %s", (reservation_id,))
            self.db_conn.commit()
            return True
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def checkout_reservation(self, reservation_id):
        cursor = None
        try:
            self.db_conn.rollback()
            self.db_conn.start_transaction()
            cursor = self.db_conn.cursor(dictionary=True)
            
            # Pessimistic lock on reservation
            cursor.execute("SELECT room_id, status FROM reservations WHERE reservation_id = %s FOR UPDATE", (reservation_id,))
            res = cursor.fetchone()
            if not res:
                raise Exception("Selected reservation not found.")
                
            if res['status'] != 'CheckedIn':
                raise Exception("Only active 'CheckedIn' reservations can be checked out.")
                
            room_id = res['room_id']
            # Release room to Available
            cursor.execute("UPDATE rooms SET status = 'Available' WHERE room_id = %s", (room_id,))
            # Update reservation to CheckedOut
            cursor.execute("UPDATE reservations SET status = 'CheckedOut' WHERE reservation_id = %s", (reservation_id,))
            self.db_conn.commit()
            return True
        except Exception as e:
            self.db_conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()

    def search_reservations(self, search_query):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT res.reservation_id, g.fullname, g.email, r.room_number, r.room_type, "
                "res.check_in_date, res.check_out_date, res.total_amount, res.status "
                "FROM reservations res "
                "JOIN guests g ON res.guest_id = g.guest_id "
                "JOIN rooms r ON res.room_id = r.room_id "
                "WHERE g.fullname LIKE %s OR r.room_number LIKE %s "
                "ORDER BY res.check_in_date DESC"
            )
            match_param = f"%{search_query}%"
            cursor.execute(query, (match_param, match_param))
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_dashboard_metrics(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            # Rev and Avg Booking Value
            cursor.execute(
                "SELECT SUM(total_amount) as revenue, "
                "AVG(total_amount) as val_avg FROM reservations WHERE status != 'Cancelled'"
            )
            res_stats = cursor.fetchone()
            # Pending
            cursor.execute(
                "SELECT COUNT(*) as pending_count FROM reservations WHERE status IN ('Requested', 'Paid')"
            )
            pending_stats = cursor.fetchone()
            # Check-ins
            cursor.execute(
                "SELECT COUNT(*) as active_checkins FROM reservations WHERE status = 'CheckedIn'"
            )
            active_stats = cursor.fetchone()
            return {
                'revenue': res_stats['revenue'],
                'val_avg': res_stats['val_avg'],
                'pending_count': pending_stats['pending_count'],
                'active_checkins': active_stats['active_checkins']
            }
        finally:
            if cursor:
                cursor.close()

    def get_room_type_revenue(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT r.room_type, COUNT(res.reservation_id) as booking_count, IFNULL(SUM(res.total_amount), 0) as type_revenue "
                "FROM rooms r "
                "LEFT JOIN reservations res ON r.room_id = res.room_id AND res.status != 'Cancelled' "
                "GROUP BY r.room_type"
            )
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_visual_room_revenue(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT r.room_type, SUM(res.total_amount) as revenue "
                "FROM reservations res "
                "JOIN rooms r ON res.room_id = r.room_id "
                "WHERE res.status != 'Cancelled' "
                "GROUP BY r.room_type"
            )
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_audit_metrics(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT COUNT(*) as total_bookings, "
                "IFNULL(SUM(total_amount), 0) as total_revenue, "
                "IFNULL(MAX(total_amount), 0) as max_transaction, "
                "IFNULL(AVG(DATEDIFF(check_out_date, check_in_date)), 0) as avg_stay_length "
                "FROM reservations WHERE status != 'Cancelled'"
            )
            cursor.execute(query)
            return cursor.fetchone()
        finally:
            if cursor:
                cursor.close()

    def get_audit_room_types(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT r.room_type, "
                "COUNT(res.reservation_id) as booking_count, "
                "IFNULL(SUM(res.total_amount), 0) as total_revenue, "
                "IFNULL(AVG(DATEDIFF(res.check_out_date, res.check_in_date)), 0) as avg_stay_duration "
                "FROM rooms r "
                "LEFT JOIN reservations res ON r.room_id = res.room_id AND res.status != 'Cancelled' "
                "GROUP BY r.room_type "
                "ORDER BY total_revenue DESC"
            )
            cursor.execute(query)
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()

    def get_chronological_ledger(self):
        cursor = None
        try:
            cursor = self.db_conn.cursor(dictionary=True)
            query = (
                "SELECT res.reservation_id, g.fullname, g.email, r.room_number, r.room_type, "
                "res.check_in_date, res.check_out_date, res.total_amount, res.status "
                "FROM reservations res "
                "JOIN guests g ON res.guest_id = g.guest_id "
                "JOIN rooms r ON res.room_id = r.room_id "
                "WHERE res.status != 'Cancelled' "
                "ORDER BY res.check_in_date ASC"
            )
            cursor.execute(query)
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()
