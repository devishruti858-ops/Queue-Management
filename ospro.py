import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from datetime import datetime, timedelta
import threading
import time
import os

# --- THEMES PALETTE DEFINITIONS (12 Themes) ---
THEMES = {
    "Midnight Blue": {"bg": "#1e1e2f", "fg": "#ffffff", "accent": "#4a90e2", "panel": "#2a2a40"},
    "Emerald Forest": {"bg": "#1b2d2a", "fg": "#e0f2f1", "accent": "#00897b", "panel": "#243b37"},
    "Sunset Orange": {"bg": "#2c221e", "fg": "#fbe9e7", "accent": "#f4511e", "panel": "#3d302b"},
    "Cyberpunk Neon": {"bg": "#0f0e17", "fg": "#fffffe", "accent": "#ff8906", "panel": "#2e2b3c"},
    "Coffee Brown": {"bg": "#3e2723", "fg": "#efebe9", "accent": "#8d6e63", "panel": "#4e342e"},
    "Royal Purple": {"bg": "#21132d", "fg": "#f3e5f5", "accent": "#ab47bc", "panel": "#311b42"},
    "Teal Breeze": {"bg": "#004d40", "fg": "#e0f2f1", "accent": "#26a69a", "panel": "#00695c"},
    "Rose Gold": {"bg": "#3c2a2b", "fg": "#f7f1f0", "accent": "#d4a373", "panel": "#4d3839"},
    "Charcoal Steel": {"bg": "#262626", "fg": "#f0f0f0", "accent": "#595959", "panel": "#333333"},
    "Arctic Frost": {"bg": "#eef2f3", "fg": "#2c3e50", "accent": "#3498db", "panel": "#ffffff"},
    "Cherry Blossom": {"bg": "#2b1b22", "fg": "#fce4ec", "accent": "#ec407a", "panel": "#3c2630"},
    "Classic Clam": {"bg": "#ece9d8", "fg": "#000000", "accent": "#3a6ea5", "panel": "#dfdbce"}
}

# --- DATABASE SETUP & 12 DEMO SAMPLES WITH SAFE MIGRATION ---
def init_db():
    conn = sqlite3.connect("job_queue.db")
    cursor = conn.cursor()
    
    # Create table with complete schema if it doesn't exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            payload TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING',
            priority TEXT DEFAULT 'MEDIUM',
            run_at TEXT DEFAULT '2026-01-01 00:00:00',
            created_at TEXT NOT NULL
        )
    """)
    
    # Safe migration check for existing databases missing columns
    cursor.execute("PRAGMA table_info(jobs)")
    columns = [column[1] for column in cursor.fetchall()]
    if "priority" not in columns:
        cursor.execute("ALTER TABLE jobs ADD COLUMN priority TEXT DEFAULT 'MEDIUM'")
        conn.commit()
    if "run_at" not in columns:
        cursor.execute("ALTER TABLE jobs ADD COLUMN run_at TEXT DEFAULT '2026-01-01 00:00:00'")
        conn.commit()

    cursor.execute("SELECT COUNT(*) FROM jobs")
    if cursor.fetchone()[0] == 0:
        now = datetime.now()
        demo_jobs = [
            ("Send Welcome Email", "user_id: 101, email: alice@example.com", "PENDING", "HIGH", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Generate PDF Report", "report_type: monthly_sales, format: pdf", "PENDING", "MEDIUM", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Process Video Upload", "file_name: tutorial.mp4, resolution: 1080p", "RUNNING", "HIGH", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Sync Database Backup", "target: cloud_s3, size: 450MB", "COMPLETED", "LOW", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Send Push Notification", "campaign_id: 402, recipients: 1500", "PENDING", "LOW", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Optimize Indexing", "table: transactions, type: b-tree", "PENDING", "MEDIUM", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Generate Invoices", "batch_id: INV-8891, count: 42", "COMPLETED", "HIGH", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Clear Temp Cache", "directory: /var/tmp/cache", "PENDING", "LOW", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Analyze Log Metrics", "source: nginx_access.log", "RUNNING", "MEDIUM", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Verify SSL Certificate", "domain: api.enterprise.org", "PENDING", "HIGH", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Data Migration", "source: mysql_v1, target: pg_v2", "COMPLETED", "HIGH", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")),
            ("Webhook Dispatcher", "event: payment.success, retries: 0", "PENDING", "MEDIUM", now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S"))
        ]
        cursor.executemany("INSERT INTO jobs (name, payload, status, priority, run_at, created_at) VALUES (?, ?, ?, ?, ?, ?)", demo_jobs)
        conn.commit()
        
    conn.close()

# --- APPLICATION CLASS ---
class JobQueueApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Enterprise Job Queue Management System")
        self.root.geometry("1060x720")
        self.root.minsize(900, 580)
        
        # User Preferences & Worker State
        self.font_family = "Segoe UI"
        self.font_size = 10
        self.current_theme = "Midnight Blue"
        self.font_color = "#ffffff"
        self.auto_worker_running = False

        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        init_db()
        self.apply_theme_settings()
        self.create_widgets()
        self.load_jobs()

        self.poll_delayed_jobs()

    def apply_theme_settings(self):
        t = THEMES[self.current_theme]
        f = self.font_family
        s = self.font_size
        fg_color = self.font_color

        self.style.configure(".", background=t["bg"], foreground=fg_color)
        self.style.configure("Heading.TLabel", font=(f, s + 6, "bold"), background=t["bg"], foreground=t["accent"])
        self.style.configure("TLabel", font=(f, s), background=t["bg"], foreground=fg_color)
        self.style.configure("TButton", font=(f, s, "bold"), padding=6)
        self.style.configure("Treeview.Heading", font=(f, s, "bold"))
        self.style.configure("Treeview", font=(f, s), rowheight=30)
        self.style.configure("TNotebook.Tab", font=(f, s, "bold"), padding=[14, 8])
        self.style.configure("TLabelframe", background=t["bg"], foreground=fg_color)
        self.style.configure("TLabelframe.Label", font=(f, s, "bold"), background=t["bg"], foreground=t["accent"])

        try:
            self.root.configure(bg=t["bg"])
        except Exception:
            pass

    def create_widgets(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.dashboard_tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.dashboard_tab, text=" 📊 Job Dashboard ")

        self.settings_tab = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(self.settings_tab, text=" ⚙️ Settings & Customization ")

        self.build_dashboard_widgets(self.dashboard_tab)
        self.build_settings_widgets(self.settings_tab)

    def build_dashboard_widgets(self, parent):
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 10))

        title_label = ttk.Label(header_frame, text="Job Queue Control Center", style="Heading.TLabel")
        title_label.pack(side=tk.LEFT)

        self.metric_label = ttk.Label(header_frame, text="Total: 0 | Pending: 0 | Running: 0 | Delayed: 0 | Completed: 0", font=(self.font_family, 10, "bold"))
        self.metric_label.pack(side=tk.RIGHT, padx=5)

        filter_frame = ttk.Frame(parent)
        filter_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(filter_frame, text="Filter Status:").pack(side=tk.LEFT, padx=(0, 5))
        self.filter_combo = ttk.Combobox(filter_frame, values=["ALL", "PENDING", "RUNNING", "DELAYED", "COMPLETED"], state="readonly", width=14)
        self.filter_combo.set("ALL")
        self.filter_combo.pack(side=tk.LEFT, padx=5)
        self.filter_combo.bind("<<ComboboxSelected>>", lambda e: self.load_jobs())

        ttk.Label(filter_frame, text="Search Job:").pack(side=tk.LEFT, padx=(15, 5))
        self.search_entry = ttk.Entry(filter_frame, width=22)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<KeyRelease>", lambda e: self.load_jobs())

        content_frame = ttk.Frame(parent)
        content_frame.pack(fill=tk.BOTH, expand=True)

        left_panel = ttk.LabelFrame(content_frame, text=" Job Actions & Batching ", padding=15)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 15))

        ttk.Label(left_panel, text="Job Name:").pack(anchor="w", pady=(1, 1))
        self.job_name_entry = ttk.Entry(left_panel, width=26)
        self.job_name_entry.pack(anchor="w", pady=(0, 6))

        ttk.Label(left_panel, text="Job Payload / Data:").pack(anchor="w", pady=(1, 1))
        self.job_payload_entry = ttk.Entry(left_panel, width=26)
        self.job_payload_entry.pack(anchor="w", pady=(0, 6))

        ttk.Label(left_panel, text="Job Priority:").pack(anchor="w", pady=(1, 1))
        self.priority_combo = ttk.Combobox(left_panel, values=["HIGH", "MEDIUM", "LOW"], state="readonly", width=24)
        self.priority_combo.set("MEDIUM")
        self.priority_combo.pack(anchor="w", pady=(0, 6))

        ttk.Label(left_panel, text="Delay Timer (Seconds):").pack(anchor="w", pady=(1, 1))
        self.delay_entry = ttk.Entry(left_panel, width=26)
        self.delay_entry.insert(0, "0")
        self.delay_entry.pack(anchor="w", pady=(0, 10))

        ttk.Button(left_panel, text="➕ Add Job to Queue", command=self.add_job).pack(fill=tk.X, pady=3)
        ttk.Button(left_panel, text="🚀 Create Batch Jobs (x5)", command=self.create_batch_jobs).pack(fill=tk.X, pady=3)
        ttk.Button(left_panel, text="▶ Process Next Job", command=self.process_job).pack(fill=tk.X, pady=3)
        
        self.worker_btn = ttk.Button(left_panel, text="▶ Start Auto-Worker", command=self.toggle_auto_worker)
        self.worker_btn.pack(fill=tk.X, pady=3)

        ttk.Button(left_panel, text="📥 Export Logs to CSV", command=self.export_to_csv).pack(fill=tk.X, pady=3)
        ttk.Button(left_panel, text="Refresh Queue", command=self.load_jobs).pack(fill=tk.X, pady=3)
        ttk.Button(left_panel, text="Clear Completed", command=self.clear_completed).pack(fill=tk.X, pady=(10, 3))

        right_panel = ttk.Frame(content_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        columns = ("ID", "Name", "Payload", "Priority", "Status", "Run At", "Created At")
        self.tree = ttk.Treeview(right_panel, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Name", text="Job Name")
        self.tree.heading("Payload", text="Payload")
        self.tree.heading("Priority", text="Priority")
        self.tree.heading("Status", text="Status")
        self.tree.heading("Run At", text="Run At / Ready Time")
        self.tree.heading("Created At", text="Created At")

        self.tree.column("ID", width=35, anchor="center")
        self.tree.column("Name", width=115, anchor="w")
        self.tree.column("Payload", width=135, anchor="w")
        self.tree.column("Priority", width=70, anchor="center")
        self.tree.column("Status", width=85, anchor="center")
        self.tree.column("Run At", width=130, anchor="center")
        self.tree.column("Created At", width=130, anchor="center")

        self.tree.tag_configure("PENDING", foreground="#f39c12")
        self.tree.tag_configure("RUNNING", foreground="#3498db")
        self.tree.tag_configure("DELAYED", foreground="#9b59b6")
        self.tree.tag_configure("COMPLETED", foreground="#2ecc71")

        scrollbar = ttk.Scrollbar(right_panel, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def build_settings_widgets(self, parent):
        ttk.Label(parent, text="Appearance, Themes & Font Customization", style="Heading.TLabel").pack(anchor="w", pady=(0, 15))

        settings_frame = ttk.LabelFrame(parent, text=" Personalization Preferences ", padding=20)
        settings_frame.pack(fill=tk.X, pady=5)

        ttk.Label(settings_frame, text="Select Theme Preset (12 Available):").grid(row=0, column=0, sticky="w", pady=10)
        self.theme_combo = ttk.Combobox(settings_frame, values=list(THEMES.keys()), state="readonly", width=24)
        self.theme_combo.set(self.current_theme)
        self.theme_combo.grid(row=0, column=1, padx=15, pady=10, sticky="w")

        ttk.Label(settings_frame, text="Select Font Style:").grid(row=1, column=0, sticky="w", pady=10)
        font_options = ["Segoe UI", "Arial", "Calibri", "Consolas", "Tahoma", "Verdana", "Helvetica", "Georgia", "Courier New"]
        self.font_combo = ttk.Combobox(settings_frame, values=font_options, state="readonly", width=24)
        self.font_combo.set(self.font_family)
        self.font_combo.grid(row=1, column=1, padx=15, pady=10, sticky="w")

        ttk.Label(settings_frame, text="Select Font Size:").grid(row=2, column=0, sticky="w", pady=10)
        self.size_combo = ttk.Combobox(settings_frame, values=[9, 10, 11, 12, 13, 14], state="readonly", width=24)
        self.size_combo.set(self.font_size)
        self.size_combo.grid(row=2, column=1, padx=15, pady=10, sticky="w")

        ttk.Label(settings_frame, text="Select Text Color:").grid(row=3, column=0, sticky="w", pady=10)
        color_options = {
            "Pure White": "#ffffff",
            "Soft Silver": "#e0e0e0",
            "Neon Cyan": "#00ffff",
            "Lime Green": "#00ffcc",
            "Warm Ivory": "#fffaed",
            "Gold Yellow": "#ffd700",
            "Light Pink": "#ffc0cb",
            "Charcoal Dark": "#111111"
        }
        self.color_map = color_options
        self.color_combo = ttk.Combobox(settings_frame, values=list(color_options.keys()), state="readonly", width=24)
        self.color_combo.set("Pure White")
        self.color_combo.grid(row=3, column=1, padx=15, pady=10, sticky="w")

        save_btn = ttk.Button(parent, text="Apply All Customizations", command=self.apply_settings)
        save_btn.pack(anchor="w", pady=20)

    def apply_settings(self):
        self.current_theme = self.theme_combo.get()
        self.font_family = self.font_combo.get()
        self.font_size = int(self.size_combo.get())
        
        selected_color_name = self.color_combo.get()
        self.font_color = self.color_map.get(selected_color_name, "#ffffff")

        self.apply_theme_settings()
        self.load_jobs()
        messagebox.showinfo("Success", "Customization preferences applied successfully!")

    def add_job(self):
        name = self.job_name_entry.get().strip()
        payload = self.job_payload_entry.get().strip()
        priority = self.priority_combo.get()
        delay_str = self.delay_entry.get().strip()

        if not name or not payload:
            messagebox.showerror("Validation Error", "Please fill in both Job Name and Payload.")
            return

        try:
            delay_sec = int(delay_str) if delay_str else 0
        except ValueError:
            messagebox.showerror("Validation Error", "Delay timer must be a valid integer number of seconds.")
            return

        now = datetime.now()
        run_at = now + timedelta(seconds=delay_sec)
        status = "DELAYED" if delay_sec > 0 else "PENDING"
        
        created_str = now.strftime("%Y-%m-%d %H:%M:%S")
        run_str = run_at.strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect("job_queue.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO jobs (name, payload, status, priority, run_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                       (name, payload, status, priority, run_str, created_str))
        conn.commit()
        conn.close()

        self.job_name_entry.delete(0, tk.END)
        self.job_payload_entry.delete(0, tk.END)
        self.delay_entry.delete(0, tk.END)
        self.delay_entry.insert(0, "0")
        self.load_jobs()

    def create_batch_jobs(self):
        now = datetime.now()
        created_str = now.strftime("%Y-%m-%d %H:%M:%S")
        
        batch_items = [
            (f"Batch Task #{i}", f"payload_batch_index: {i}, region: us-east", "PENDING", "MEDIUM", created_str, created_str)
            for i in range(1, 6)
        ]

        conn = sqlite3.connect("job_queue.db")
        cursor = conn.cursor()
        cursor.executemany("INSERT INTO jobs (name, payload, status, priority, run_at, created_at) VALUES (?, ?, ?, ?, ?, ?)", batch_items)
        conn.commit()
        conn.close()

        self.load_jobs()
        messagebox.showinfo("Batch Created", "Successfully generated and added 5 batch jobs to the queue!")

    def poll_delayed_jobs(self):
        try:
            conn = sqlite3.connect("job_queue.db")
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("UPDATE jobs SET status = 'PENDING' WHERE status = 'DELAYED' AND run_at <= ?", (now_str,))
            if cursor.rowcount > 0:
                conn.commit()
                self.load_jobs()
            conn.close()
        except Exception:
            pass
        
        self.root.after(1000, self.poll_delayed_jobs)

    def load_jobs(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        status_filter = self.filter_combo.get()
        search_query = self.search_entry.get().strip() if hasattr(self, 'search_entry') else ""

        conn = sqlite3.connect("job_queue.db")
        cursor = conn.cursor()
        
        query = "SELECT id, name, payload, priority, status, run_at, created_at FROM jobs WHERE 1=1"
        params = []

        if status_filter != "ALL":
            query += " AND status = ?"
            params.append(status_filter)

        if search_query:
            query += " AND (name LIKE ? OR payload LIKE ?)"
            params.extend([f"%{search_query}%", f"%{search_query}%"])

        query += " ORDER BY CASE priority WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END, id ASC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()

        cursor.execute("SELECT COUNT(*), SUM(status='PENDING'), SUM(status='RUNNING'), SUM(status='DELAYED'), SUM(status='COMPLETED') FROM jobs")
        metrics = cursor.fetchone()
        total, pending, running, delayed, completed = metrics[0] or 0, metrics[1] or 0, metrics[2] or 0, metrics[3] or 0, metrics[4] or 0
        conn.close()

        self.metric_label.config(text=f"Total: {total} | Pending: {pending} | Running: {running} | Delayed: {delayed} | Completed: {completed}")

        for row in rows:
            status = row[4]
            self.tree.insert("", tk.END, values=row, tags=(status,))

    def process_job(self):
        conn = sqlite3.connect("job_queue.db")
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name FROM jobs WHERE status = 'PENDING' 
            ORDER BY CASE priority WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END, id ASC 
            LIMIT 1
        """)
        job = cursor.fetchone()

        if not job:
            conn.close()
            return False

        job_id, job_name = job

        cursor.execute("UPDATE jobs SET status = 'RUNNING' WHERE id = ?", (job_id,))
        conn.commit()
        conn.close()
        
        self.root.after(0, self.load_jobs)
        time.sleep(1.5)

        conn = sqlite3.connect("job_queue.db")
        cursor = conn.cursor()
        cursor.execute("UPDATE jobs SET status = 'COMPLETED' WHERE id = ?", (job_id,))
        conn.commit()
        conn.close()
        
        self.root.after(0, self.load_jobs)
        return True

    def toggle_auto_worker(self):
        if not self.auto_worker_running:
            self.auto_worker_running = True
            self.worker_btn.config(text="⏹ Stop Auto-Worker")
            threading.Thread(target=self.run_background_worker, daemon=True).start()
            messagebox.showinfo("Auto-Worker", "Background multi-threaded worker started successfully!")
        else:
            self.auto_worker_running = False
            self.worker_btn.config(text="▶ Start Auto-Worker")
            messagebox.showinfo("Auto-Worker", "Background worker stopped.")

    def run_background_worker(self):
        while self.auto_worker_running:
            processed = self.process_job()
            if not processed:
                time.sleep(2)

    def export_to_csv(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            title="Export Job Queue Logs"
        )
        if not file_path:
            return

        try:
            conn = sqlite3.connect("job_queue.db")
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, payload, priority, status, run_at, created_at FROM jobs")
            rows = cursor.fetchall()
            conn.close()

            import csv
            with open(file_path, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["ID", "Job Name", "Payload", "Priority", "Status", "Run At", "Created At"])
                writer.writerows(rows)

            messagebox.showinfo("Export Successful", f"Job logs exported successfully to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export CSV: {e}")

    def clear_completed(self):
        conn = sqlite3.connect("job_queue.db")
        cursor = conn.cursor()
        cursor.execute("DELETE FROM jobs WHERE status = 'COMPLETED'")
        conn.commit()
        conn.close()
        self.load_jobs()

# --- RUN APPLICATION ---
if __name__ == "__main__":
    root = tk.Tk()
    app = JobQueueApp(root)
    root.mainloop()
