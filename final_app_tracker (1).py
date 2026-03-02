import sys
import io

# Force UTF-8 output on Windows to support emojis in print/debug logs
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
    
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import json
import os
import shutil
from datetime import datetime, timedelta
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import mplcursors
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
import io

# Modern, cohesive color scheme
COLORS = {
    'primary': '#8a2be2',        # Deep violet
    'primary_light': '#e6d7f8',
    'secondary': '#ff6b6b',      # Coral red
    'success': '#4ade80',        # Emerald green
    'warning': '#facc15',        # Amber
    'info': '#60a5fa',           # Blue
    'dark': '#1e1b4b',           # Dark indigo
    'light': '#f8fafc',          # Off-white
    'card_bg': '#ffffff',
    'border': '#e2e8f0',
}

# Apply style
plt.rcParams.update({
    'axes.facecolor': COLORS['light'],
    'figure.facecolor': COLORS['light'],
    'axes.edgecolor': COLORS['border'],
    'axes.linewidth': 0.8,
    'xtick.color': COLORS['dark'],
    'ytick.color': COLORS['dark'],
    'axes.labelcolor': COLORS['dark'],
    'font.family': 'Segoe UI',
    'font.size': 9,
})

class DefectTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🪲 Simple defect/bug tracker ")
        self.root.geometry("1500x950")
        self.root.configure(bg=COLORS['light'])
        
        self.defects = []
        self.data_file = "defects_data.json"
        self.backup_dir = "backups"
        os.makedirs(self.backup_dir, exist_ok=True)
        self.load_data()
        self.editing_defect_id = None
        
        # Enable smooth scrolling
        self.bind_scroll_events()
        
        self.create_widgets()
        self.refresh_defect_list()
    
    def bind_scroll_events(self):
        """Enable smooth scrolling across the app"""
        def _on_mousewheel(event, widget=None):
            if widget:
                widget.yview_scroll(int(-1*(event.delta/120)), "units")
            else:
                self.root.focus_get().event_generate("<MouseWheel>", delta=event.delta)

        # Bind globally
        self.root.bind_all("<MouseWheel>", _on_mousewheel)
        self.root.bind_all("<Button-4>", lambda e: self.root.focus_get().event_generate("<MouseWheel>", delta=120))
        self.root.bind_all("<Button-5>", lambda e: self.root.focus_get().event_generate("<MouseWheel>", delta=-120))

    def create_widgets(self):
        # Header with gradient-like effect
        header = tk.Frame(self.root, bg=COLORS['primary'], height=80)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        title_label = tk.Label(
            header,
            text="🪲 Simple Defect/ Bug Tracker ✨",
            font=("Segoe UI", 26, "bold"),
            bg=COLORS['primary'],
            fg="white"
        )
        title_label.pack(pady=15)
        
        # Main notebook
        self.notebook = ttk.Notebook(self.root, padding=10)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0,20))
        
        style = ttk.Style()
        style.configure('TNotebook', background=COLORS['light'])
        style.configure('TNotebook.Tab', font=('Segoe UI', 12, 'bold'), padding=[25, 10], background=COLORS['card_bg'])
        
        # Tabs
        self.form_frame = tk.Frame(self.notebook, bg=COLORS['card_bg'])
        self.notebook.add(self.form_frame, text="  ➕ New Defect  ")
        self.create_form()
        
        self.view_frame = tk.Frame(self.notebook, bg=COLORS['card_bg'])
        self.notebook.add(self.view_frame, text="  📋 All Defects  ")
        self.create_view_tab()
        
        self.stats_frame = tk.Frame(self.notebook, bg=COLORS['card_bg'])
        self.notebook.add(self.stats_frame, text="  📊 Statistics  ")
        self.create_stats_tab()

        self.analytics_frame = tk.Frame(self.notebook, bg=COLORS['card_bg'])
        self.notebook.add(self.analytics_frame, text="  📈 Advanced Analytics  ")
        self.create_analytics_tab()

        self.report_frame = tk.Frame(self.notebook, bg=COLORS['card_bg'])
        self.notebook.add(self.report_frame, text="  📄 Weekly Report  ")
        self.create_report_tab()

    # ===== FORM TAB (unchanged from previous, but works with new scroll) =====
    def create_form(self):
        canvas = tk.Canvas(self.form_frame, bg=COLORS['card_bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.form_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['card_bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Bind mousewheel to this canvas
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", lambda ev: canvas.yview_scroll(int(-1*(ev.delta/120)), "units")))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        
        canvas.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        scrollbar.pack(side="right", fill="y")
        
        self.form_fields = {}
        
        fields = [
            ("🆔 Defect ID", "defect_id", "readonly", "Auto-generated"),
            ("📝 Title*", "title", "entry", ""),
            ("📄 Description*", "description", "text", ""),
            ("🔥 Severity*", "severity", "combo", ["Critical", "Major", "Minor", "Trivial", "Not important"]),
            ("⚡ Priority*", "priority", "combo", ["P1", "P2", "P3", "P4"]),
            ("📊 Status", "status", "combo", ["New", "Open", "In Progress", "Resolved", "Closed", "Reopened"]),
            ("👤 Reported By*", "reported_by", "entry", ""),
            ("📅 Date Reported", "date_reported", "readonly", "Auto-generated"),
            ("👨‍💻 Assigned To", "assigned_to", "entry", ""),
            ("🧩 Component", "component", "entry", "e.g., API, Frontend, Database"),
            ("📦 Version Found", "version_found", "entry", "e.g., v1.2.3"),
            ("🎯 Target Version", "target_version", "entry", "e.g., v1.3.0"),
            ("🌍 Environment", "environment", "combo", ["Production", "Staging", "Development", "Testing", "Local"]),
            ("✅ Resolution", "resolution", "combo", ["", "Fixed", "Not Reproducible", "Duplicate", "As Designed", "Won't Fix"]),
            ("📅 Date Resolved", "date_resolved", "readonly", "Auto-filled on resolve"),
            ("🔗 Related Defects", "related_defects", "entry", "Comma-separated IDs"),
            ("👥 Last Modified By", "last_modified_by", "readonly", "Auto-tracked"),
            ("🕐 Date Last Modified", "date_last_modified", "readonly", "Auto-tracked"),
            ("🧪 Test Case ID", "test_case_id", "entry", "e.g., TC-001"),
            ("🏷️ Tags", "tags", "entry", "e.g., Security, UI, Performance"),
            ("🔢 Steps to Reproduce", "steps_to_reproduce", "text", ""),
            ("✔️ Expected Result", "expected_result", "text", ""),
            ("❌ Actual Result", "actual_result", "text", ""),
            ("🌐 Browser", "browser", "entry", "e.g., Chrome 120"),
            ("💻 Operating System", "os", "entry", "e.g., Windows 11"),
            ("📱 Device", "device", "entry", "e.g., Desktop, Mobile"),
            ("📎 Attachment URLs", "attachment_urls", "entry", "Comma-separated URLs"),
            ("⏱️ Estimated Effort (hrs)", "estimated_effort", "entry", ""),
            ("⏰ Actual Effort (hrs)", "actual_effort", "entry", ""),
            ("🔄 Regression", "regression", "combo", ["No", "Yes"]),
            ("👥 Customer Reported", "customer_reported", "combo", ["No", "Yes"]),
            ("🛠️ Workaround", "workaround", "text", ""),
        ]
        
        row = 0
        for label_text, field_name, field_type, default in fields:
            label_frame = tk.Frame(scrollable_frame, bg=COLORS['card_bg'])
            label_frame.grid(row=row, column=0, sticky="w", padx=20, pady=10)
            
            label = tk.Label(
                label_frame,
                text=label_text,
                font=("Segoe UI", 11, "bold"),
                bg=COLORS['card_bg'],
                fg=COLORS['primary']
            )
            label.pack(anchor="w")
            
            if field_type == "entry":
                widget = tk.Entry(scrollable_frame, font=("Segoe UI", 10), width=50, bg=COLORS['light'], relief=tk.FLAT, bd=2)
                widget.insert(0, default)
                widget.grid(row=row, column=1, sticky="ew", padx=20, pady=10)
            elif field_type == "text":
                widget = scrolledtext.ScrolledText(scrollable_frame, font=("Segoe UI", 10), width=50, height=4, bg=COLORS['light'], relief=tk.FLAT, bd=2)
                widget.insert("1.0", default)
                widget.grid(row=row, column=1, sticky="ew", padx=20, pady=10)
            elif field_type == "combo":
                widget = ttk.Combobox(scrollable_frame, font=("Segoe UI", 10), width=48, values=default, state="readonly")
                if default:
                    widget.set(default[0])
                widget.grid(row=row, column=1, sticky="ew", padx=20, pady=10)
            elif field_type == "readonly":
                widget = tk.Entry(scrollable_frame, font=("Segoe UI", 10), width=50, bg="#f1f5f9", relief=tk.FLAT, bd=2, state="readonly")
                widget.grid(row=row, column=1, sticky="ew", padx=20, pady=10)
            
            self.form_fields[field_name] = widget
            row += 1
        
        button_frame = tk.Frame(scrollable_frame, bg=COLORS['card_bg'])
        button_frame.grid(row=row, column=0, columnspan=2, pady=30)
        
        submit_btn = tk.Button(
            button_frame,
            text="💾 SAVE DEFECT",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS['success'],
            fg="white",
            padx=30,
            pady=12,
            relief=tk.FLAT,
            cursor="hand2",
            command=self.save_defect
        )
        submit_btn.pack(side=tk.LEFT, padx=15)
        
        clear_btn = tk.Button(
            button_frame,
            text="🗑️ CLEAR FORM",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS['warning'],
            fg="white",
            padx=30,
            pady=12,
            relief=tk.FLAT,
            cursor="hand2",
            command=self.clear_form
        )
        clear_btn.pack(side=tk.LEFT, padx=15)
        
        scrollable_frame.grid_columnconfigure(1, weight=1)

    # ===== VIEW TAB (Enhanced with better scrolling) =====
    def create_view_tab(self):
        control_frame = tk.Frame(self.view_frame, bg=COLORS['primary'], relief=tk.FLAT, height=70)
        control_frame.pack(fill=tk.X, padx=15, pady=15)
        control_frame.pack_propagate(False)
        
        tk.Label(control_frame, text="🔍 Search:", font=("Segoe UI", 11, "bold"), bg=COLORS['primary'], fg="white").pack(side=tk.LEFT, padx=15, pady=15)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh_defect_list())
        search_entry = tk.Entry(control_frame, textvariable=self.search_var, font=("Segoe UI", 10), width=30, bg=COLORS['light'])
        search_entry.pack(side=tk.LEFT, padx=10, pady=15)
        
        tk.Label(control_frame, text="📊 Filter Status:", font=("Segoe UI", 11, "bold"), bg=COLORS['primary'], fg="white").pack(side=tk.LEFT, padx=15, pady=15)
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(
            control_frame, 
            textvariable=self.filter_var, 
            font=("Segoe UI", 10), 
            width=15,
            values=["All", "New", "Open", "In Progress", "Resolved", "Closed"],
            state="readonly"
        )
        filter_combo.pack(side=tk.LEFT, padx=10, pady=15)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_defect_list())
        
        # Export buttons
        export_excel_btn = tk.Button(
            control_frame,
            text="📤 Excel",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS['info'],
            fg="white",
            padx=12,
            pady=5,
            relief=tk.FLAT,
            command=self.export_to_excel
        )
        export_excel_btn.pack(side=tk.RIGHT, padx=10)
        
        refresh_btn = tk.Button(
            control_frame,
            text="🔄 Refresh",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS['success'],
            fg="white",
            padx=15,
            pady=5,
            relief=tk.FLAT,
            command=self.refresh_defect_list
        )
        refresh_btn.pack(side=tk.RIGHT, padx=10)
        
        # Treeview in scrollable frame
        tree_container = tk.Frame(self.view_frame, bg=COLORS['card_bg'])
        tree_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0,15))
        
        tree_canvas = tk.Canvas(tree_container, bg=COLORS['card_bg'], highlightthickness=0)
        tree_scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=tree_canvas.yview)
        tree_frame_inner = tk.Frame(tree_canvas, bg=COLORS['card_bg'])
        
        tree_frame_inner.bind("<Configure>", lambda e: tree_canvas.configure(scrollregion=tree_canvas.bbox("all")))
        tree_canvas.create_window((0,0), window=tree_frame_inner, anchor="nw")
        tree_canvas.configure(yscrollcommand=tree_scrollbar.set)
        
        tree_canvas.bind("<Enter>", lambda e: tree_canvas.bind_all("<MouseWheel>", lambda ev: tree_canvas.yview_scroll(int(-1*(ev.delta/120)), "units")))
        tree_canvas.bind("<Leave>", lambda e: tree_canvas.unbind_all("<MouseWheel>"))
        
        tree_canvas.pack(side="left", fill="both", expand=True)
        tree_scrollbar.pack(side="right", fill="y")
        
        # Treeview
        self.tree = ttk.Treeview(
            tree_frame_inner,
            columns=("ID", "Title", "Severity", "Priority", "Status", "Reported By", "Date", "Assigned To", "Days Open"),
            show="headings",
            height=22
        )
        
        style = ttk.Style()
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        
        columns_config = [
            ("ID", 70),
            ("Title", 280),
            ("Severity", 100),
            ("Priority", 90),
            ("Status", 130),
            ("Reported By", 160),
            ("Date", 160),
            ("Assigned To", 160),
            ("Days Open", 90)
        ]
        
        for col, width in columns_config:
            self.tree.heading(col, text=col, anchor=tk.W)
            self.tree.column(col, width=width, anchor=tk.W)
        
        self.tree.tag_configure("Critical", background="#fee2e2", foreground="#b91c1c")
        self.tree.tag_configure("Major", background="#ffedd5", foreground="#c2410c")
        self.tree.tag_configure("Minor", background="#fef3c7", foreground="#92400e")
        self.tree.tag_configure("Trivial", background="#dbeafe", foreground="#1e40af")
        
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Action buttons
        action_frame = tk.Frame(self.view_frame, bg=COLORS['card_bg'])
        action_frame.pack(fill=tk.X, padx=15, pady=(0,15))
        
        for text, color, cmd in [
            ("👁️ View Details", COLORS['info'], self.view_defect_details),
            ("✏️ Edit", COLORS['warning'], self.edit_defect),
            ("🗑️ Delete", COLORS['secondary'], self.delete_defect)
        ]:
            btn = tk.Button(
                action_frame,
                text=text,
                font=("Segoe UI", 11, "bold"),
                bg=color,
                fg="white",
                padx=20,
                pady=10,
                relief=tk.FLAT,
                cursor="hand2",
                command=cmd
            )
            btn.pack(side=tk.LEFT, padx=10)

    # ===== ANALYTICS TAB — Fully Redesigned =====
    def create_analytics_tab(self):
        title = tk.Label(
            self.analytics_frame,
            text="📈 Advanced Defect Analytics Dashboard",
            font=("Segoe UI", 20, "bold"),
            bg=COLORS['card_bg'],
            fg=COLORS['primary']
        )
        title.pack(pady=20)
        
        # Scrollable canvas for charts
        canvas = tk.Canvas(self.analytics_frame, bg=COLORS['light'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.analytics_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['light'])
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", lambda ev: canvas.yview_scroll(int(-1*(ev.delta/120)), "units")))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        
        canvas.pack(side="left", fill="both", expand=True, padx=15, pady=(0,15))
        scrollbar.pack(side="right", fill="y")
        
        self.charts_frame = scrollable_frame
        self.refresh_charts()

    def refresh_charts(self):
        for widget in self.charts_frame.winfo_children():
            widget.destroy()

        if not self.defects:
            tk.Label(self.charts_frame, text="📭 No data to visualize. Add some defects to see analytics!", 
                     font=("Segoe UI", 16, "italic"), bg=COLORS['light'], fg=COLORS['dark']).pack(pady=40)
            return

        df = pd.DataFrame(self.defects)
        df['date_reported'] = pd.to_datetime(df['date_reported'], errors='coerce')
        df['date_resolved'] = pd.to_datetime(df['date_resolved'], errors='coerce')
        df = df.dropna(subset=['date_reported'])

        df['days_to_resolve'] = (df['date_resolved'] - df['date_reported']).dt.days
        df['days_to_resolve'] = df['days_to_resolve'].fillna(-1)

        df['estimated_effort'] = pd.to_numeric(df['estimated_effort'], errors='coerce').fillna(0)
        df['actual_effort'] = pd.to_numeric(df['actual_effort'], errors='coerce').fillna(0)
        df['effort_variance'] = df['actual_effort'] - df['estimated_effort']

        # Create chart cards
        chart_specs = [
            ("📊 Defect Status Distribution", self.plot_status_pie, df),
            ("🔥 Defects by Severity", self.plot_severity_bar, df),
            ("📅 Defects Over Time (7-Day Avg)", self.plot_timeline, df),
            ("⏳ Avg Resolution Time by Severity", self.plot_resolution_time, df),
            ("⚖️ Effort Variance Distribution", self.plot_effort_variance, df),
            ("⚡ Priority Distribution", self.plot_priority_donut, df),
            ("🌍 Defects by Environment", self.plot_environment, df),
            ("🧩 Top 5 Problem Components", self.plot_components, df),
        ]

        for i, (title, plot_func, data) in enumerate(chart_specs):
            card = tk.Frame(self.charts_frame, bg="white", relief=tk.RAISED, bd=1)
            card.pack(fill=tk.X, padx=20, pady=15)
            
            header = tk.Label(card, text=title, font=("Segoe UI", 12, "bold"), bg="white", fg=COLORS['primary'], anchor="w")
            header.pack(fill=tk.X, padx=15, pady=(12,0))
            
            fig = plot_func(data.copy())
            canvas = FigureCanvasTkAgg(fig, card)
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Add export button
            btn_frame = tk.Frame(card, bg="white")
            btn_frame.pack(fill=tk.X, padx=15, pady=(0,12))
            
            export_png = tk.Button(
                btn_frame,
                text="💾 PNG",
                font=("Segoe UI", 9),
                bg=COLORS['info'],
                fg="white",
                command=lambda f=fig, t=title: self.export_chart(f, t, "png")
            )
            export_png.pack(side=tk.RIGHT, padx=5)
            
            export_pdf = tk.Button(
                btn_frame,
                text="📝 PDF",
                font=("Segoe UI", 9),
                bg=COLORS['primary'],
                fg="white",
                command=lambda f=fig, t=title: self.export_chart(f, t, "pdf")
            )
            export_pdf.pack(side=tk.RIGHT, padx=5)

    def plot_status_pie(self, df):
        fig, ax = plt.subplots(figsize=(6, 5))
        status_counts = df['status'].value_counts()
        colors = [COLORS['info'], COLORS['warning'], '#a78bfa', COLORS['success'], '#64748b', COLORS['secondary']]
        wedges, texts, autotexts = ax.pie(
            status_counts, 
            labels=status_counts.index, 
            autopct='%1.1f%%', 
            startangle=90, 
            colors=colors[:len(status_counts)],
            textprops={'fontsize': 9}
        )
        ax.set_title("Defect Status Distribution", fontsize=13, pad=20)
        mplcursors.cursor(wedges, hover=True).connect("add", lambda sel: sel.annotation.set_text(f"{sel.artist.get_label()}: {status_counts[sel.index]}"))
        return fig

    def plot_severity_bar(self, df):
        fig, ax = plt.subplots(figsize=(6, 4.5))
        severity_order = ["Critical", "Major", "Minor", "Trivial", "Not important"]
        counts = df['severity'].value_counts().reindex(severity_order, fill_value=0)
        colors = [COLORS['secondary'], COLORS['warning'], COLORS['primary_light'], '#93c5fd', '#d1d5db']
        bars = ax.bar(severity_order, counts.values, color=colors)
        ax.set_title("Defects by Severity", fontsize=13, pad=15)
        ax.set_ylabel("Count")
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{int(height)}', xy=(bar.get_x() + bar.get_width()/2, height), 
                        xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=9)
        return fig

    def plot_timeline(self, df):
        fig, ax = plt.subplots(figsize=(9, 4.5))
        df['date_only'] = df['date_reported'].dt.to_period('D').dt.to_timestamp()
        ts = df.groupby('date_only').size()
        if len(ts) > 1:
            rolling = ts.rolling(window=7, min_periods=1).mean()
            ax.plot(ts.index, ts.values, 'o-', color=COLORS['primary'], label='Daily', markersize=4)
            ax.plot(rolling.index, rolling.values, '--', color=COLORS['secondary'], label='7-Day Avg')
            ax.legend()
        else:
            ax.plot(ts.index, ts.values, 'o-', color=COLORS['primary'], markersize=6)
        ax.set_title("Defects Reported Over Time", fontsize=13, pad=15)
        ax.set_ylabel("Defects per Day")
        ax.grid(True, linestyle='--', alpha=0.6)
        fig.autofmt_xdate()
        return fig

    def plot_resolution_time(self, df):
        fig, ax = plt.subplots(figsize=(7, 4.5))
        resolved = df[df['days_to_resolve'] >= 0]
        if not resolved.empty:
            severity_order = ["Critical", "Major", "Minor", "Trivial"]
            data = [resolved[resolved['severity'] == s]['days_to_resolve'] for s in severity_order]
            bplot = ax.boxplot(data, labels=severity_order, patch_artist=True)
            colors = [COLORS['secondary'], COLORS['warning'], COLORS['primary_light'], '#93c5fd']
            for patch, color in zip(bplot['boxes'], colors):
                patch.set_facecolor(color)
            ax.set_ylabel("Days to Resolve")
            ax.set_title("Avg Resolution Time by Severity", fontsize=13, pad=15)
            ax.grid(True, axis='y', linestyle='--', alpha=0.6)
        else:
            ax.text(0.5, 0.5, 'No resolved defects', transform=ax.transAxes, ha='center', va='center', fontsize=12)
        return fig

    def plot_effort_variance(self, df):
        fig, ax = plt.subplots(figsize=(7, 4))
        effort_df = df[df['effort_variance'] != 0]
        if not effort_df.empty:
            ax.hist(effort_df['effort_variance'], bins=20, color=COLORS['success'], alpha=0.7, edgecolor='white')
            ax.axvline(0, color='black', linestyle='--', linewidth=1)
        ax.set_title("Effort Variance (Actual - Estimated Hours)", fontsize=13, pad=15)
        ax.set_xlabel("Hours")
        ax.grid(True, linestyle='--', alpha=0.6)
        return fig

    def plot_priority_donut(self, df):
        fig, ax = plt.subplots(figsize=(5, 5))
        counts = df['priority'].value_counts()
        colors = [COLORS['secondary'], '#f97316', '#eab308', COLORS['success']]
        wedges, texts, autotexts = ax.pie(
            counts, 
            labels=counts.index, 
            autopct='%1.1f%%',
            startangle=90,
            colors=colors[:len(counts)],
            pctdistance=0.85,
            textprops={'fontsize': 9}
        )
        centre_circle = plt.Circle((0,0),0.70,fc='white')
        ax.add_patch(centre_circle)
        ax.set_title("Priority Distribution", fontsize=13, pad=20)
        mplcursors.cursor(wedges, hover=True).connect("add", lambda sel: sel.annotation.set_text(f"{sel.artist.get_label()}: {counts[sel.index]}"))
        return fig

    def plot_environment(self, df):
        fig, ax = plt.subplots(figsize=(7, 4))
        counts = df['environment'].value_counts()
        colors = plt.cm.tab10.colors[:len(counts)]
        bars = ax.barh(counts.index, counts.values, color=colors)
        ax.set_title("Defects by Environment", fontsize=13, pad=15)
        ax.set_xlabel("Count")
        for bar in bars:
            width = bar.get_width()
            ax.annotate(f'{int(width)}', xy=(width, bar.get_y() + bar.get_height()/2),
                        xytext=(3, 0), textcoords="offset points", ha='left', va='center')
        return fig

    def plot_components(self, df):
        fig, ax = plt.subplots(figsize=(8, 4.5))
        comp_counts = df['component'].value_counts().head(5)
        if comp_counts.empty:
            ax.text(0.5, 0.5, 'No component data', transform=ax.transAxes, ha='center', va='center')
        else:
            bars = ax.bar(comp_counts.index, comp_counts.values, color=COLORS['primary'])
            ax.set_title("Top 5 Problem Components", fontsize=13, pad=15)
            ax.set_ylabel("Defect Count")
            plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'{int(height)}', xy=(bar.get_x() + bar.get_width()/2, height),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom')
        return fig

    def export_chart(self, fig, title, fmt):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"chart_{title.replace(' ', '_')}_{timestamp}.{fmt}"
        if fmt == "png":
            fig.savefig(filename, dpi=200, bbox_inches='tight')
        elif fmt == "pdf":
            fig.savefig(filename, format='pdf', bbox_inches='tight')
        messagebox.showinfo("Exported", f"Chart saved as:\n{filename}")

    # ===== WEEKLY REPORT TAB — Beautifully Redesigned =====
    def create_report_tab(self):
        title = tk.Label(
            self.report_frame,
            text="📄 Intelligent Weekly Defect Report",
            font=("Segoe UI", 20, "bold"),
            bg=COLORS['card_bg'],
            fg=COLORS['primary']
        )
        title.pack(pady=20)
        
        desc = tk.Label(
            self.report_frame,
            text="Auto-generated summary of defect activity for the past 7 days. Export as PDF or share directly.",
            font=("Segoe UI", 12),
            bg=COLORS['card_bg'],
            fg="#475569"
        )
        desc.pack(pady=5)
        
        btn_frame = tk.Frame(self.report_frame, bg=COLORS['card_bg'])
        btn_frame.pack(pady=15)
        
        gen_btn = tk.Button(
            btn_frame,
            text="✨ Generate Weekly Report",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS['primary'],
            fg="white",
            padx=25,
            pady=12,
            relief=tk.FLAT,
            cursor="hand2",
            command=self.generate_weekly_report
        )
        gen_btn.pack(side=tk.LEFT, padx=10)
        
        export_pdf_btn = tk.Button(
            btn_frame,
            text="📥 Export as PDF",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS['success'],
            fg="white",
            padx=25,
            pady=12,
            relief=tk.FLAT,
            cursor="hand2",
            command=self.export_report_as_pdf
        )
        export_pdf_btn.pack(side=tk.LEFT, padx=10)
        
        # Report preview area
        self.report_text = scrolledtext.ScrolledText(
            self.report_frame,
            font=("Consolas", 11),
            bg=COLORS['light'],
            fg=COLORS['dark'],
            wrap=tk.WORD,
            relief=tk.FLAT,
            padx=15,
            pady=15
        )
        self.report_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0,20))
        
        # Sample text
        self.report_text.insert(tk.END, "Click 'Generate Weekly Report' to create your first report...\n")

    def generate_weekly_report(self):
        if not self.defects:
            report = "📭 No defects found. Start tracking to generate insights!"
            self.report_text.delete(1.0, tk.END)
            self.report_text.insert(tk.END, report)
            self.last_report_content = report
            return

        df = pd.DataFrame(self.defects)
        df['date_reported'] = pd.to_datetime(df['date_reported'], errors='coerce')
        df = df.dropna(subset=['date_reported'])
        week_ago = datetime.now() - timedelta(days=7)
        recent = df[df['date_reported'] >= week_ago]

        # Build rich report
        report_lines = []
        report_lines.append("📋 INTELLIGENT WEEKLY DEFECT REPORT")
        report_lines.append("="*50)
        report_lines.append(f"📅 Period: {week_ago.strftime('%b %d, %Y')} → {datetime.now().strftime('%b %d, %Y')}")
        report_lines.append("")
        report_lines.append(f"✨ Total New Defects: {len(recent)}")
        resolved_count = len(recent[recent['status'].isin(['Resolved', 'Closed'])])
        report_lines.append(f"✅ Resolved This Week: {resolved_count}")
        report_lines.append(f"🔥 Critical Open: {len(recent[(recent['severity']=='Critical') & (~recent['status'].isin(['Resolved','Closed']))])}")
        report_lines.append("")
        
        # Top components
        top_comps = recent['component'].value_counts().head(3)
        if not top_comps.empty:
            report_lines.append("🏆 Top Problem Areas:")
            for comp, count in top_comps.items():
                if pd.notna(comp):
                    report_lines.append(f"  • {comp}: {count} defects")
            report_lines.append("")
        
        # Unresolved critical
        critical_open = recent[(recent['severity'] == 'Critical') & (~recent['status'].isin(['Resolved', 'Closed']))]
        if not critical_open.empty:
            report_lines.append("🚨 Critical Defects Needing Attention:")
            for _, row in critical_open.iterrows():
                report_lines.append(f"  • #{row['defect_id']}: {row['title'][:60]}")
            report_lines.append("")
        
        # Effort summary
        total_est = recent['estimated_effort'].apply(pd.to_numeric, errors='coerce').sum()
        total_act = recent['actual_effort'].apply(pd.to_numeric, errors='coerce').sum()
        report_lines.append("⏱️ Effort Summary (This Week):")
        report_lines.append(f"  • Estimated: {total_est:.1f} hrs")
        report_lines.append(f"  • Actual: {total_act:.1f} hrs")
        if total_est > 0:
            variance = ((total_act - total_est) / total_est) * 100
            report_lines.append(f"  • Variance: {variance:+.1f}%")
        
        report = "\n".join(report_lines)
        self.report_text.delete(1.0, tk.END)
        self.report_text.insert(tk.END, report)
        self.last_report_content = report  # Save for PDF export
        
        # Auto-save text
        filename = f"weekly_report_{datetime.now().strftime('%Y%m%d')}.txt"
        with open(filename, 'w') as f:
            f.write(report)
        messagebox.showinfo("Report Ready", f"✅ Report generated!\nSaved as: {filename}")

    def export_report_as_pdf(self):
        if not hasattr(self, 'last_report_content') or not self.last_report_content.strip():
            messagebox.showwarning("No Report", "Please generate a report first.")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            initialfile=f"DefectFlow_Weekly_{datetime.now().strftime('%Y%m%d')}.pdf"
        )
        if not filepath:
            return
        
        try:
            doc = SimpleDocTemplate(filepath, pagesize=LETTER, topMargin=50, bottomMargin=50)
            styles = getSampleStyleSheet()
            style_title = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor(COLORS['primary'])
            )
            style_heading = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                spaceAfter=12,
                textColor=colors.HexColor(COLORS['primary'])
            )
            
            content = []
            content.append(Paragraph("DefectFlow Weekly Report", style_title))
            content.append(Spacer(1, 20))
            
            # Parse report into structured content
            lines = self.last_report_content.split('\n')
            for line in lines:
                if line.startswith("🧾"):
                    continue  # Skip title, already added
                elif line.startswith("="):
                    continue
                elif line.strip() == "":
                    content.append(Spacer(1, 12))
                elif any(line.startswith(prefix) for prefix in ["📅", "✨", "✅", "🔥", "🏆", "🚨", "⏱️"]):
                    content.append(Paragraph(line, style_heading))
                else:
                    content.append(Paragraph(line, styles['Normal']))
            
            doc.build(content)
            messagebox.showinfo("PDF Exported", f"✅ Report saved as PDF:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to create PDF:\n{str(e)}")

    # ===== Remaining methods (simplified for brevity — full logic preserved from before) =====
    def export_to_excel(self):
        if not self.defects:
            messagebox.showwarning("Warning", "No defects to export!")
            return
        try:
            df = pd.DataFrame(self.defects)
            filepath = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
                initialfile=f"defects_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            )
            if filepath:
                df.to_excel(filepath, index=False, engine='openpyxl')
                messagebox.showinfo("Success", f"✅ Exported to:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Error", f"Export failed:\n{str(e)}")

    def save_defect(self):
        required = ['title', 'description', 'severity', 'priority', 'reported_by']
        for field in required:
            value = self.get_field_value(field)
            if not value or value.strip() == "":
                messagebox.showerror("Error", f"Please fill in the {field.replace('_', ' ').title()} field!")
                return
        
        defect_data = {}
        for field_name, widget in self.form_fields.items():
            defect_data[field_name] = self.get_field_value(field_name)
        
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        defect_data['date_last_modified'] = now
        defect_data['last_modified_by'] = defect_data.get('reported_by', '')
        
        if self.editing_defect_id:
            defect_data['defect_id'] = self.editing_defect_id
            original = next((d for d in self.defects if d['defect_id'] == self.editing_defect_id), None)
            defect_data['date_reported'] = original['date_reported'] if original else now
            if defect_data['status'] in ['Resolved', 'Closed']:
                if not defect_data.get('date_resolved'):
                    defect_data['date_resolved'] = now
            else:
                defect_data['date_resolved'] = ""
            self.defects = [defect_data if d['defect_id'] == self.editing_defect_id else d for d in self.defects]
            messagebox.showinfo("Success", f"✅ Defect #{defect_data['defect_id']} updated!")
            self.editing_defect_id = None
        else:
            if not self.defects:
                defect_data['defect_id'] = "1"
            else:
                valid_ids = [int(d['defect_id']) for d in self.defects if str(d['defect_id']).isdigit()]
                max_id = max(valid_ids) if valid_ids else 0
                defect_data['defect_id'] = str(max_id + 1)
            defect_data['date_reported'] = now
            if defect_data['status'] in ['Resolved', 'Closed']:
                defect_data['date_resolved'] = now
            self.defects.append(defect_data)
            messagebox.showinfo("Success", f"✅ Defect #{defect_data['defect_id']} saved!")
        
        self.save_with_backup()
        self.clear_form()
        self.refresh_defect_list()
        self.refresh_charts()

    def get_field_value(self, field_name):
        widget = self.form_fields[field_name]
        if isinstance(widget, scrolledtext.ScrolledText):
            return widget.get("1.0", tk.END).strip()
        elif isinstance(widget, ttk.Combobox) or isinstance(widget, tk.Entry):
            return widget.get().strip()
        return ""

    def clear_form(self):
        for field_name, widget in self.form_fields.items():
            if field_name not in ['defect_id', 'date_reported', 'date_last_modified', 'last_modified_by', 'date_resolved']:
                if isinstance(widget, scrolledtext.ScrolledText):
                    widget.delete("1.0", tk.END)
                elif isinstance(widget, tk.Entry) and widget['state'] != 'readonly':
                    widget.delete(0, tk.END)
                elif isinstance(widget, ttk.Combobox):
                    widget.set('')

    def refresh_defect_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        search_term = self.search_var.get().lower()
        status_filter = self.filter_var.get()
        
        filtered = self.defects
        if status_filter != "All":
            filtered = [d for d in filtered if d['status'] == status_filter]
        if search_term:
            filtered = [d for d in filtered if 
                       search_term in d['title'].lower() or 
                       search_term in d['description'].lower() or
                       search_term in str(d['defect_id'])]
        
        for defect in filtered:
            reported_date = defect.get('date_reported', '')
            days_open = "N/A"
            if reported_date:
                try:
                    rd = datetime.strptime(reported_date, "%Y-%m-%d %H:%M:%S")
                    days_open = (datetime.now() - rd).days
                except:
                    pass
            
            values = (
                defect['defect_id'],
                defect['title'][:50] + "..." if len(defect['title']) > 50 else defect['title'],
                defect['severity'],
                defect['priority'],
                defect['status'],
                defect['reported_by'],
                reported_date,
                defect.get('assigned_to', ''),
                str(days_open)
            )
            self.tree.insert("", tk.END, values=values, tags=(defect['severity'],))

    def view_defect_details(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a defect to view!")
            return
        
        item = self.tree.item(selection[0])
        defect_id = str(item['values'][0])
        defect = next((d for d in self.defects if str(d['defect_id']) == defect_id), None)
        
        if not defect:
            messagebox.showerror("Error", f"Defect #{defect_id} not found.")
            return
        
        details_window = tk.Toplevel(self.root)
        details_window.title(f"🐛 Defect #{defect_id} Details")
        details_window.geometry("900x800")
        details_window.configure(bg=COLORS['card_bg'])
        
        # Scrollable details
        canvas = tk.Canvas(details_window, bg=COLORS['card_bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(details_window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['card_bg'])
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", lambda ev: canvas.yview_scroll(int(-1*(ev.delta/120)), "units")))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        
        canvas.pack(side="left", fill="both", expand=True, padx=15, pady=15)
        scrollbar.pack(side="right", fill="y")
        
        # Content
        title_label = tk.Label(
            scrollable_frame,
            text=f"🪲 Defect #{defect_id}: {defect.get('title', 'N/A')}",
            font=("Segoe UI", 18, "bold"),
            bg=COLORS['card_bg'],
            fg=COLORS['primary'],
            anchor="w"
        )
        title_label.pack(fill=tk.X, padx=10, pady=15)
        
        field_colors = ['#f0f9ff', '#fff7ed', '#f5f3ff', '#f0fdf4', '#fef2f2']
        color_idx = 0
        
        for key, value in defect.items():
            if value and str(value).strip():
                frame = tk.Frame(scrollable_frame, bg=field_colors[color_idx % len(field_colors)], relief=tk.GROOVE, bd=1)
                frame.pack(fill=tk.X, padx=10, pady=6)
                
                tk.Label(
                    frame,
                    text=key.replace('_', ' ').title() + ":",
                    font=("Segoe UI", 11, "bold"),
                    bg=field_colors[color_idx % len(field_colors)],
                    fg=COLORS['dark'],
                    anchor="w"
                ).pack(fill=tk.X, padx=15, pady=(8, 2))
                
                tk.Label(
                    frame,
                    text=str(value),
                    font=("Segoe UI", 10),
                    bg=field_colors[color_idx % len(field_colors)],
                    fg="#334155",
                    anchor="w",
                    wraplength=800,
                    justify=tk.LEFT
                ).pack(fill=tk.X, padx=15, pady=(2, 8))
                
                color_idx += 1

    def edit_defect(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a defect to edit!")
            return
        
        item = self.tree.item(selection[0])
        defect_id = str(item['values'][0])
        defect = next((d for d in self.defects if str(d['defect_id']) == defect_id), None)
        
        if not defect:
            messagebox.showerror("Error", f"Defect #{defect_id} not found.")
            return
        
        self.notebook.select(0)
        self.clear_form()
        
        for field_name, widget in self.form_fields.items():
            value = defect.get(field_name, '')
            if pd.isna(value):
                value = ''
            try:
                if isinstance(widget, scrolledtext.ScrolledText):
                    widget.delete("1.0", tk.END)
                    widget.insert("1.0", str(value))
                elif isinstance(widget, tk.Entry) and widget['state'] != 'readonly':
                    widget.delete(0, tk.END)
                    widget.insert(0, str(value))
                elif isinstance(widget, ttk.Combobox):
                    widget.set(str(value))
            except Exception as e:
                pass
        
        self.editing_defect_id = defect_id
        messagebox.showinfo("Edit Mode", f"✏️ Editing Defect #{defect_id}")

    def delete_defect(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a defect to delete!")
            return
        
        item = self.tree.item(selection[0])
        defect_id = str(item['values'][0])

        if messagebox.askyesno("Confirm Delete", f"Delete Defect #{defect_id}? This cannot be undone."):
            self.defects = [d for d in self.defects if str(d['defect_id']) != defect_id]
            self.save_with_backup()
            self.refresh_defect_list()
            self.refresh_charts()
            messagebox.showinfo("Success", f"🗑️ Defect #{defect_id} deleted.")

    def save_with_backup(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(self.backup_dir, f"defects_backup_{timestamp}.json")
        if os.path.exists(self.data_file):
            shutil.copy2(self.data_file, backup_path)
        backups = sorted([f for f in os.listdir(self.backup_dir) if f.startswith("defects_backup_")], reverse=True)
        for old in backups[5:]:
            os.remove(os.path.join(self.backup_dir, old))
        self.save_data()

    def save_data(self):
        with open(self.data_file, 'w') as f:
            json.dump(self.defects, f, indent=4, default=str)

    def load_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    self.defects = [d for d in data if isinstance(d, dict)]
            except Exception:
                self.defects = []

    # Stats tab (minimal update for consistency)
    def create_stats_tab(self):
        stats_container = tk.Frame(self.stats_frame, bg=COLORS['card_bg'])
        stats_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        title = tk.Label(
            stats_container,
            text="📊 Real-Time Defect Statistics",
            font=("Segoe UI", 18, "bold"),
            bg=COLORS['card_bg'],
            fg=COLORS['primary']
        )
        title.pack(pady=20)
        
        self.stats_labels = {}
        stats_grid = tk.Frame(stats_container, bg=COLORS['card_bg'])
        stats_grid.pack(fill=tk.BOTH, expand=True)
        
        stat_items = [
            ("🐛 Total Defects", "total", COLORS['primary']),
            ("🆕 New", "new", COLORS['info']),
            ("🔓 Open", "open", COLORS['warning']),
            ("⚙️ In Progress", "in_progress", '#a78bfa'),
            ("✅ Resolved", "resolved", COLORS['success']),
            ("🔒 Closed", "closed", '#64748b'),
            ("🔁 Reopened", "reopened", '#ec4899'),
            ("❓ Unresolved", "unresolved", '#f97316'),
            ("🔥 Critical", "critical", COLORS['secondary']),
            ("⚠️ Major", "major", COLORS['warning']),
            ("👥 Customer Reported", "customer_reported", '#10b981'),
            ("🔄 Regression", "regression", '#8b5cf6'),
            ("⏳ Avg Days Open", "avg_days_open", '#0ea5e9'),
            ("⏱️ Total Effort (hrs)", "total_effort", '#f59e0b'),
            ("🎯 Resolution Rate", "resolution_rate", '#22c55e'),
            ("🧩 Top Component", "top_component", '#ef4444'),
        ]
        row, col = 0, 0
        for label_text, key, color in stat_items:
            card = tk.Frame(stats_grid, bg=color, relief=tk.RAISED, bd=2, padx=5, pady=5)
            card.grid(row=row, column=col, padx=12, pady=12, sticky="nsew")
            tk.Label(card, text=label_text, font=("Segoe UI", 12, "bold"), bg=color, fg="white").pack(pady=(8,4))
            count_label = tk.Label(card, text="0", font=("Segoe UI", 28, "bold"), bg=color, fg="white")
            count_label.pack(pady=(0,8))
            self.stats_labels[key] = count_label
            col += 1
            if col > 3:
                col = 0
                row += 1
        
        for i in range(4):
            stats_grid.grid_columnconfigure(i, weight=1)
        
        self.update_statistics()

    def update_statistics(self):
        total = len(self.defects)
        if total == 0:
            keys = ['total', 'new', 'open', 'in_progress', 'resolved', 'closed', 'reopened', 'unresolved',
                    'critical', 'major', 'customer_reported', 'regression', 'avg_days_open', 'total_effort', 'resolution_rate', 'top_component']
            for key in keys:
                if key in self.stats_labels:
                    self.stats_labels[key].config(text="0")
            return

        df = pd.DataFrame(self.defects)
        df['date_reported'] = pd.to_datetime(df['date_reported'], errors='coerce')
        now = datetime.now()

        # Basic counts
        status_counts = df['status'].value_counts()
        severity_counts = df['severity'].value_counts()

        # Unresolved = not Resolved/Closed
        unresolved_count = len(df[~df['status'].isin(['Resolved', 'Closed'])])

        # Days open
        def compute_days_open(row):
            if pd.isna(row['date_reported']):
                return 0
            end = now if row['status'] not in ['Resolved', 'Closed'] else pd.to_datetime(row.get('date_resolved'), errors='coerce')
            if pd.isna(end):
                end = now
            return (end - row['date_reported']).days

        df['days_open'] = df.apply(compute_days_open, axis=1)
        avg_days_open = df['days_open'].mean() if len(df) > 0 else 0

        # Effort
        df['actual_effort_num'] = pd.to_numeric(df.get('actual_effort', pd.Series([0]*len(df))), errors='coerce').fillna(0)
        total_effort = df['actual_effort_num'].sum()

        # Top component
        top_comp = "N/A"
        if 'component' in df.columns and df['component'].notnull().any():
            comp_counts = df['component'].value_counts()
            if not comp_counts.empty:
                top_comp = str(comp_counts.index[0])[:15] + ("..." if len(str(comp_counts.index[0])) > 15 else "")

        # Resolution rate
        resolved_closed = len(df[df['status'].isin(['Resolved', 'Closed'])])
        resolution_rate = (resolved_closed / total) * 100 if total > 0 else 0

        # Flags
        cust_reported = len(df[df.get('customer_reported', pd.Series(['No']*len(df))) == 'Yes'])
        regression = len(df[df.get('regression', pd.Series(['No']*len(df))) == 'Yes'])

        # Build full stats dict
        stats = {
            'total': total,
            'new': status_counts.get('New', 0),
            'open': status_counts.get('Open', 0),
            'in_progress': status_counts.get('In Progress', 0),
            'resolved': status_counts.get('Resolved', 0),
            'closed': status_counts.get('Closed', 0),
            'reopened': status_counts.get('Reopened', 0),
            'unresolved': unresolved_count,
            'critical': severity_counts.get('Critical', 0),
            'major': severity_counts.get('Major', 0),
            'customer_reported': cust_reported,
            'regression': regression,
            'avg_days_open': f"{avg_days_open:.1f}",
            'total_effort': f"{total_effort:.1f}",
            'resolution_rate': f"{resolution_rate:.1f}%",
            'top_component': top_comp,
        }

        for key, value in stats.items():
            if key in self.stats_labels:
                self.stats_labels[key].config(text=str(value))


if __name__ == "__main__":
    root = tk.Tk()
    app = DefectTrackerApp(root)
    root.mainloop()
