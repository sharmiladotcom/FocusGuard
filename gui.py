
import os
import sys
import subprocess
import threading
import tkinter as tk
import customtkinter as ctk

from tkinter import ttk, messagebox
from pathlib import Path
from datetime import date, timedelta
from queue import Queue, Empty

from PIL import Image

from database import (
    initialize_database,
    get_connection
)

from analytics import (
    get_summary,
    get_daily_trends,
    get_top_distraction,
    format_duration,
    format_percentage
)

from recommendations import generate_recommendations


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")


BG = "#10141E"
SIDEBAR = "#151C29"
PANEL = "#1E293B"
GREEN = "#22C55E"
GREEN_DARK = "#15803D"
WHITE = "#F1F5F9"
MUTED = "#94A3B8"
ORANGE = "#F59E0B"
RED = "#EF4444"


class FocusGuardApp(ctk.CTk):

    def __init__(self):

        super().__init__()

        initialize_database()

        self.title(
            "FocusGuard - Intelligent Study Assistant"
        )

        self.geometry("1200x800")

        self.minsize(1000, 650)

        self.configure(fg_color=BG)

        self.study_process = None
        self.graph_process = None

        self.output_queue = Queue()

        self.current_page = "Dashboard"

        self.include_test = tk.BooleanVar(
            value=False
        )

        self.session_mode = tk.StringVar(
            value="Real Study"
        )

        self.status_var = tk.StringVar(
            value="Ready"
        )

        self.session_log = []

        self.graph_images = []

        self.navigation_buttons = {}

        self.closing = False

        self.grid_columnconfigure(
            1, weight=1
        )

        self.grid_rowconfigure(
            0, weight=1
        )

        self.create_sidebar()

        self.create_main_area()

        self.show_dashboard()

        self.protocol(
            "WM_DELETE_WINDOW",
            self.on_close
        )

        self.after(
            200,
            self.poll_process
        )

    # =================================
    # SIDEBAR
    # =================================

    def create_sidebar(self):

        self.sidebar = ctk.CTkFrame(

            self,

            width=220,

            corner_radius=0,

            fg_color=SIDEBAR

        )

        self.sidebar.grid(

            row=0,

            column=0,

            sticky="nsew"

        )

        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(

            self.sidebar,

            text="FocusGuard",

            font=ctk.CTkFont(
                size=26,
                weight="bold"
            ),

            text_color=GREEN

        ).pack(
            pady=(35, 0)
        )

        ctk.CTkLabel(

            self.sidebar,

            text="Intelligent Study Assistant",

            font=ctk.CTkFont(size=12),

            text_color=MUTED

        ).pack(
            pady=(0, 35)
        )

        pages = {

            "Dashboard":
                self.show_dashboard,

            "Study Session":
                self.show_study,

            "Session History":
                self.show_history,

            "Analytics":
                self.show_analytics,

            "Recommendations":
                self.show_recommendations,

            "About":
                self.show_about

        }

        for name, command in pages.items():

            button = ctk.CTkButton(

                self.sidebar,

                text=name,

                command=command,

                height=45,

                anchor="w",

                corner_radius=8,

                fg_color="transparent",

                hover_color=PANEL,

                text_color=WHITE,

                font=ctk.CTkFont(size=15)

            )

            button.pack(

                fill="x",

                padx=15,

                pady=5

            )

            self.navigation_buttons[name] = button

        ctk.CTkLabel(

            self.sidebar,

            text="FocusGuard v1.0\nLocal Desktop Application",

            text_color=MUTED,

            font=ctk.CTkFont(size=12)

        ).pack(

            side="bottom",

            pady=25

        )

    # =================================
    # MAIN CONTENT AREA
    # =================================

    def create_main_area(self):

        self.main_area = ctk.CTkFrame(

            self,

            fg_color=BG,

            corner_radius=0

        )

        self.main_area.grid(

            row=0,

            column=1,

            sticky="nsew"

        )

        self.topbar = ctk.CTkFrame(

            self.main_area,

            fg_color=SIDEBAR,

            height=65,

            corner_radius=0

        )

        self.topbar.pack(
            fill="x"
        )

        ctk.CTkLabel(

            self.topbar,

            text="Your Personal Study Workspace",

            font=ctk.CTkFont(
                size=17,
                weight="bold"
            )

        ).pack(

            side="left",

            padx=25,

            pady=18

        )

        ctk.CTkLabel(

            self.topbar,

            textvariable=self.status_var,

            text_color=GREEN,

            font=ctk.CTkFont(size=14)

        ).pack(

            side="right",

            padx=25

        )

        self.content = ctk.CTkScrollableFrame(

            self.main_area,

            fg_color=BG,

            corner_radius=0

        )

        self.content.pack(

            fill="both",

            expand=True,

            padx=15,

            pady=15

        )

    def clear_page(self, page):

        for widget in self.content.winfo_children():

            widget.destroy()

        self.graph_images.clear()

        self.current_page = page

        for name, button in (
            self.navigation_buttons.items()
        ):

            button.configure(

                fg_color=(

                    GREEN_DARK

                    if name == page

                    else "transparent"

                )

            )

    def heading(self, title, subtitle):

        ctk.CTkLabel(

            self.content,

            text=title,

            font=ctk.CTkFont(
                size=30,
                weight="bold"
            ),

            text_color=WHITE

        ).pack(

            anchor="w",

            padx=12,

            pady=(10, 0)

        )

        ctk.CTkLabel(

            self.content,

            text=subtitle,

            font=ctk.CTkFont(size=14),

            text_color=MUTED,

            wraplength=700,

            justify="left"

        ).pack(

            anchor="w",

            padx=12,

            pady=(0, 20)

        )

    def data_filter(self, refresh_command):

        frame = ctk.CTkFrame(

            self.content,

            fg_color="transparent"

        )

        frame.pack(

            fill="x",

            padx=12,

            pady=(0, 15)

        )

        ctk.CTkCheckBox(

            frame,

            text="Include development / test data",

            variable=self.include_test,

            command=refresh_command

        ).pack(
            side="left"
        )

        ctk.CTkButton(

            frame,

            text="Refresh",

            width=90,

            command=refresh_command

        ).pack(
            side="right"
        )

    def metric_card(
        self,
        parent,
        title,
        value,
        row,
        column
    ):

        card = ctk.CTkFrame(

            parent,

            fg_color=PANEL,

            corner_radius=12

        )

        card.grid(

            row=row,

            column=column,

            padx=7,

            pady=7,

            sticky="nsew"

        )

        ctk.CTkLabel(

            card,

            text=title,

            text_color=MUTED,

            font=ctk.CTkFont(size=14)

        ).pack(

            anchor="w",

            padx=18,

            pady=(18, 5)

        )

        ctk.CTkLabel(

            card,

            text=str(value),

            text_color=GREEN,

            font=ctk.CTkFont(
                size=27,
                weight="bold"
            )

        ).pack(

            anchor="w",

            padx=18,

            pady=(0, 18)

        )

    # =================================
    # DASHBOARD
    # =================================

    def show_dashboard(self):

        self.clear_page("Dashboard")

        self.heading(

            "Productivity Dashboard",

            "Track your study performance and "
            "build consistent focus habits."

        )

        self.data_filter(
            self.show_dashboard
        )

        today = date.today()

        summary = get_summary(

            today,

            today,

            self.include_test.get()

        )

        cards = ctk.CTkFrame(

            self.content,

            fg_color="transparent"

        )

        cards.pack(

            fill="x",

            padx=5

        )

        for column in range(3):

            cards.grid_columnconfigure(
                column,
                weight=1
            )

        metrics = [

            (
                "Today's sessions",
                summary["total_sessions"]
            ),

            (
                "Average focus",
                format_percentage(
                    summary["average_focus"]
                )
            ),

            (
                "Monitored time",
                format_duration(
                    summary["active_seconds"]
                )
            ),

            (
                "Longest streak",
                format_duration(
                    summary["longest_streak"]
                )
            ),

            (
                "Completed Pomodoros",
                summary["completed_pomodoros"]
                if summary["completed_pomodoros"]
                is not None
                else "Unavailable"
            ),

            (
                "Total warnings",
                summary["total_warnings"]
            )

        ]

        for index, (title, value) in enumerate(
            metrics
        ):

            self.metric_card(

                cards,

                title,

                value,

                index // 3,

                index % 3

            )

        self.create_weekly_chart()

        distraction, count = get_top_distraction(
            summary
        )

        panel = ctk.CTkFrame(

            self.content,

            fg_color=PANEL,

            corner_radius=12

        )

        panel.pack(

            fill="x",

            padx=12,

            pady=15

        )

        ctk.CTkLabel(

            panel,

            text="Today's Focus Summary",

            font=ctk.CTkFont(
                size=20,
                weight="bold"
            )

        ).pack(

            anchor="w",

            padx=20,

            pady=(20, 10)

        )

        percentage = summary[
            "focus_percentage"
        ]

        ctk.CTkLabel(

            panel,

            text=(

                "Focused time: "

                + format_percentage(percentage)

            ),

            text_color=GREEN

        ).pack(

            anchor="w",

            padx=20

        )

        progress = ctk.CTkProgressBar(

            panel,

            height=15,

            progress_color=GREEN

        )

        progress.pack(

            fill="x",

            padx=20,

            pady=12

        )

        progress.set(

            max(
                0,
                min(1, percentage / 100)
            )

            if percentage is not None

            else 0

        )

        ctk.CTkLabel(

            panel,

            text=(

                f"Most frequent warning: "
                f"{distraction} ({count})"

            ),

            text_color=MUTED

        ).pack(

            anchor="w",

            padx=20,

            pady=(0, 20)

        )

        ctk.CTkButton(

            self.content,

            text="Start a Study Session",

            command=self.show_study,

            height=45,

            font=ctk.CTkFont(
                size=16,
                weight="bold"
            )

        ).pack(

            fill="x",

            padx=12,

            pady=10

        )

    def create_weekly_chart(self):

        trends = get_daily_trends(

            7,

            self.include_test.get()

        )

        panel = ctk.CTkFrame(

            self.content,

            fg_color=PANEL,

            corner_radius=12

        )

        panel.pack(

            fill="x",

            padx=12,

            pady=(20, 0)

        )

        ctk.CTkLabel(

            panel,

            text="Last 7 Days - Focus Trend",

            font=ctk.CTkFont(
                size=20,
                weight="bold"
            )

        ).pack(

            anchor="w",

            padx=20,

            pady=15

        )

        chart = tk.Canvas(

            panel,

            height=210,

            bg=PANEL,

            highlightthickness=0

        )

        chart.pack(

            fill="x",

            padx=15,

            pady=(0, 15)

        )

        def draw(event=None):

            if not chart.winfo_exists():

                return

            chart.delete("all")

            width = chart.winfo_width()

            if width < 100:

                return

            left = 45
            right = width - 25

            top = 15
            bottom = 175

            for value in (0, 25, 50, 75, 100):

                y = bottom - (

                    value / 100

                ) * (bottom - top)

                chart.create_line(

                    left,

                    y,

                    right,

                    y,

                    fill="#334155",

                    dash=(3, 4)

                )

                chart.create_text(

                    22,

                    y,

                    text=f"{value}%",

                    fill=MUTED,

                    font=("Arial", 9)

                )

            previous = None

            has_data = False

            for index, record in enumerate(
                trends
            ):

                x = left + (

                    index / 6

                ) * (right - left)

                chart.create_text(

                    x,

                    195,

                    text=record["date"][5:],

                    fill=MUTED,

                    font=("Arial", 9)

                )

                score = record["average_focus"]

                if score is None:

                    previous = None

                    continue

                has_data = True

                y = bottom - (

                    max(0, min(100, score)) / 100

                ) * (bottom - top)

                if previous is not None:

                    chart.create_line(

                        previous[0],

                        previous[1],

                        x,

                        y,

                        fill=GREEN,

                        width=3

                    )

                chart.create_oval(

                    x - 4,

                    y - 4,

                    x + 4,

                    y + 4,

                    fill=GREEN,

                    outline=GREEN

                )

                previous = (x, y)

            if not has_data:

                chart.create_text(

                    width / 2,

                    90,

                    text="No study data available",

                    fill=MUTED,

                    font=("Arial", 13)

                )

        chart.bind(
            "<Configure>",
            draw
        )

    # =================================
    # STUDY SESSION
    # =================================

    def show_study(self):

        self.clear_page("Study Session")

        self.heading(

            "Study Session",

            "Start your personalized webcam-based "
            "study monitoring session."

        )

        panel = ctk.CTkFrame(

            self.content,

            fg_color=PANEL,

            corner_radius=12

        )

        panel.pack(

            fill="x",

            padx=12,

            pady=10

        )

        ctk.CTkLabel(

            panel,

            text="30:00",

            font=ctk.CTkFont(
                size=65,
                weight="bold"
            ),

            text_color=GREEN

        ).pack(
            pady=(30, 5)
        )

        ctk.CTkLabel(

            panel,

            text="Pomodoro Study Duration",

            text_color=MUTED,

            font=ctk.CTkFont(size=16)

        ).pack(
            pady=(0, 20)
        )

        ctk.CTkLabel(

            panel,

            text=(
                "30 min study  |  "
                "5 min short break  |  "
                "15 min long break"
            )

        ).pack(
            pady=10
        )

        ctk.CTkSegmentedButton(

            panel,

            values=[
                "Real Study",
                "Development Test"
            ],

            variable=self.session_mode

        ).pack(
            pady=20
        )

        self.start_button = ctk.CTkButton(

            panel,

            text="Start Monitoring",

            command=self.start_study,

            height=45,

            width=240,

            font=ctk.CTkFont(
                size=17,
                weight="bold"
            )

        )

        self.start_button.pack(
            pady=(5, 10)
        )

        if self.study_running():

            self.start_button.configure(
                state="disabled"
            )

        ctk.CTkButton(

            panel,

            text="How to End Session",

            command=self.end_instructions,

            fg_color="#475569",

            hover_color="#334155",

            width=240,

            height=40

        ).pack(
            pady=(0, 20)
        )

        ctk.CTkLabel(

            panel,

            text=(

                "The monitoring window opens separately.\n"

                "Look straight during calibration.\n"

                "Press P to pause or resume.\n"

                "Press Q to save and end your session."

            ),

            text_color=MUTED,

            justify="center"

        ).pack(
            pady=(0, 25)
        )

        ctk.CTkLabel(

            self.content,

            text="Live Session Activity",

            font=ctk.CTkFont(
                size=20,
                weight="bold"
            )

        ).pack(

            anchor="w",

            padx=12,

            pady=(20, 10)

        )

        self.log_box = ctk.CTkTextbox(

            self.content,

            height=230,

            fg_color=SIDEBAR,

            font=ctk.CTkFont(size=13)

        )

        self.log_box.pack(

            fill="x",

            padx=12,

            pady=5

        )

        self.log_box.insert(

            "end",

            "\n".join(self.session_log[-300:])

        )

        self.log_box.configure(
            state="disabled"
        )

    def study_running(self):

        return (

            self.study_process is not None

            and self.study_process.poll() is None

        )

    def start_study(self):

        if self.study_running():

            messagebox.showinfo(

                "FocusGuard",

                "A study session is already running."

            )

            return

        environment = os.environ.copy()

        environment["FOCUSGUARD_REAL_SESSION"] = (

            "1"

            if self.session_mode.get() == "Real Study"

            else "0"

        )

        self.session_log.clear()

        self.append_log(
            "Starting FocusGuard monitoring..."
        )

        try:

            self.study_process = subprocess.Popen(

                [

                    sys.executable,

                    "-u",

                    str(BASE_DIR / "face.py")

                ],

                cwd=str(BASE_DIR),

                env=environment,

                stdout=subprocess.PIPE,

                stderr=subprocess.STDOUT,

                text=True,

                encoding="utf-8",

                errors="replace",

                bufsize=1,

                creationflags=(

                    getattr(
                        subprocess,
                        "CREATE_NO_WINDOW",
                        0
                    )

                    if os.name == "nt"

                    else 0

                )

            )

            self.status_var.set(
                "Study session running"
            )

            self.start_button.configure(
                state="disabled"
            )

            threading.Thread(

                target=self.read_process_output,

                args=(self.study_process,),

                daemon=True

            ).start()

        except Exception as error:

            messagebox.showerror(

                "Unable to Start",

                str(error)

            )

    def read_process_output(self, process):

        try:

            if process.stdout:

                for line in process.stdout:

                    self.output_queue.put(

                        ("log", line.rstrip())

                    )

                process.stdout.close()

        except Exception as error:

            self.output_queue.put(

                ("log", str(error))

            )

        finally:

            code = process.wait()

            self.output_queue.put(

                ("study_finished", (process, code))

            )

    def append_log(self, message):

        self.session_log.append(message)

        self.session_log = self.session_log[-300:]

        if (

            self.current_page == "Study Session"

            and hasattr(self, "log_box")

            and self.log_box.winfo_exists()

        ):

            self.log_box.configure(
                state="normal"
            )

            self.log_box.delete(
                "1.0", "end"
            )

            self.log_box.insert(

                "end",

                "\n".join(self.session_log)

            )

            self.log_box.see("end")

            self.log_box.configure(
                state="disabled"
            )

    def end_instructions(self):

        if not self.study_running():

            messagebox.showinfo(

                "FocusGuard",

                "No study session is currently running."

            )

            return

        messagebox.showinfo(

            "Save and End Session",

            "Select the webcam monitoring window "
            "and press Q.\n\n"

            "This allows FocusGuard to save the "
            "session and distraction timeline safely."

        )

    def poll_process(self):

        if self.closing:

            return

        try:

            for _ in range(100):

                kind, data = (
                    self.output_queue.get_nowait()
                )

                if kind == "log":

                    self.append_log(data)

                elif kind == "study_finished":

                    process, code = data

                    if process is not self.study_process:

                        continue

                    self.study_process = None

                    self.status_var.set("Ready")

                    self.append_log(

                        f"Monitoring process ended "
                        f"(exit code {code})."

                    )

                    if (

                        self.current_page
                        == "Study Session"

                        and self.start_button.winfo_exists()

                    ):

                        self.start_button.configure(
                            state="normal"
                        )

                    elif self.current_page == "Dashboard":

                        self.show_dashboard()

                    elif self.current_page == "Session History":

                        self.show_history()

                    elif self.current_page == "Recommendations":

                        self.show_recommendations()

                    if code != 0:

                        messagebox.showwarning(

                            "Session Ended",

                            "Monitoring ended with an error. "
                            "Check the session activity log."

                        )

                elif kind == "graphs_finished":

                    self.graph_process = None

                    self.status_var.set(

                        "Study session running"

                        if self.study_running()

                        else "Ready"

                    )

                    success, output = data

                    if success:

                        if self.current_page == "Analytics":

                            self.show_analytics()

                        messagebox.showinfo(

                            "Analytics",

                            output or "Graph generation completed."

                        )

                    else:

                        messagebox.showerror(

                            "Graph Generation Failed",

                            output

                        )

        except Empty:

            pass

        self.after(
            200,
            self.poll_process
        )

    # =================================
    # SESSION HISTORY
    # =================================

    def show_history(self):

        self.clear_page("Session History")

        self.heading(

            "Session History",

            "Review your previous study sessions "
            "and recorded distractions."

        )

        self.data_filter(
            self.show_history
        )

        style = ttk.Style(self)

        style.theme_use("clam")

        style.configure(

            "Treeview",

            background=PANEL,

            fieldbackground=PANEL,

            foreground=WHITE,

            rowheight=34,

            borderwidth=0,

            font=("Arial", 10)

        )

        style.configure(

            "Treeview.Heading",

            background=SIDEBAR,

            foreground=WHITE,

            font=("Arial", 10, "bold")

        )

        style.map(

            "Treeview",

            background=[

                ("selected", GREEN_DARK)

            ]

        )

        table_frame = ctk.CTkFrame(

            self.content,

            fg_color=PANEL

        )

        table_frame.pack(

            fill="both",

            expand=True,

            padx=12,

            pady=10

        )

        columns = (

            "date",

            "time",

            "duration",

            "score",

            "warnings",

            "type"

        )

        table = ttk.Treeview(

            table_frame,

            columns=columns,

            show="headings",

            height=14

        )

        headings = [

            ("date", "Date", 110),

            ("time", "Time", 90),

            ("duration", "Duration", 100),

            ("score", "Focus", 100),

            ("warnings", "Warnings", 85),

            ("type", "Type", 90)

        ]

        for column, title, width in headings:

            table.heading(

                column,

                text=title

            )

            table.column(

                column,

                width=width,

                minwidth=65,

                anchor="center"

            )

        scrollbar = ttk.Scrollbar(

            table_frame,

            orient="vertical",

            command=table.yview

        )

        table.configure(

            yscrollcommand=scrollbar.set

        )

        scrollbar.pack(

            side="right",

            fill="y"

        )

        table.pack(

            side="left",

            fill="both",

            expand=True

        )

        condition = (

            ""

            if self.include_test.get()

            else "WHERE is_test = 0"

        )

        with get_connection() as connection:

            rows = connection.execute(f"""

                SELECT *

                FROM sessions

                {condition}

                ORDER BY date DESC, time DESC

            """).fetchall()

        for row in rows:

            table.insert(

                "",

                "end",

                iid=row["session_id"],

                values=(

                    row["date"],

                    row["time"],

                    format_duration(
                        row["duration_seconds"]
                    ),

                    format_percentage(
                        row["average_focus_score"]
                    ),

                    row["total_warnings"],

                    "TEST" if row["is_test"]
                    else "REAL"

                )

            )

        ctk.CTkLabel(

            self.content,

            text=f"Total sessions: {len(rows)}",

            text_color=MUTED

        ).pack(

            anchor="w",

            padx=12,

            pady=10

        )

        ctk.CTkButton(

            self.content,

            text="View Selected Session Details",

            command=lambda: self.show_session_details(
                table
            ),

            height=40

        ).pack(

            fill="x",

            padx=12,

            pady=10

        )

        table.bind(

            "<Double-1>",

            lambda event: self.show_session_details(
                table
            )

        )

    def show_session_details(self, table):

        selected = table.selection()

        if not selected:

            messagebox.showinfo(

                "Session History",

                "Select a session first."

            )

            return

        session_id = selected[0]

        with get_connection() as connection:

            session = connection.execute("""

                SELECT *

                FROM sessions

                WHERE session_id = ?

            """, (
                session_id,
            )).fetchone()

            events = connection.execute("""

                SELECT *

                FROM distraction_events

                WHERE session_id = ?

                ORDER BY elapsed_seconds, time

            """, (
                session_id,
            )).fetchall()

        if session is None:

            messagebox.showerror(

                "Session History",

                "Session record not found."

            )

            return

        window = ctk.CTkToplevel(self)

        window.title("Session Details")

        window.geometry("750x650")

        window.transient(self)

        frame = ctk.CTkScrollableFrame(

            window,

            fg_color=BG

        )

        frame.pack(

            fill="both",

            expand=True,

            padx=15,

            pady=15

        )

        ctk.CTkLabel(

            frame,

            text="Study Session Details",

            font=ctk.CTkFont(
                size=25,
                weight="bold"
            )

        ).pack(
            pady=15
        )

        details = [

            (
                "Session ID",
                session["session_id"]
            ),

            (
                "Date",
                session["date"]
            ),

            (
                "Time",
                session["time"]
            ),

            (
                "Duration",
                format_duration(
                    session["duration_seconds"]
                )
            ),

            (
                "Average focus",
                format_percentage(
                    session["average_focus_score"]
                )
            ),

            (
                "Focused time",
                format_duration(
                    session["focused_seconds"]
                )
            ),

            (
                "Distracted time",
                format_duration(
                    session["distracted_seconds"]
                )
            ),

            (
                "Longest streak",
                format_duration(
                    session["longest_streak"]
                )
            ),

            (
                "Total warnings",
                session["total_warnings"]
            ),

            (
                "Phone warnings",
                session["phone_warnings"]
            ),

            (
                "Head direction warnings",
                session["away_warnings"]
            ),

            (
                "Gaze warnings",
                session["gaze_warnings"]
            ),

            (
                "Fatigue warnings",
                session["fatigue_warnings"]
            )

        ]

        for name, value in details:

            ctk.CTkLabel(

                frame,

                text=f"{name}: {value}",

                wraplength=650,

                justify="left"

            ).pack(

                anchor="w",

                padx=15,

                pady=5

            )

        ctk.CTkLabel(

            frame,

            text="Distraction Timeline",

            font=ctk.CTkFont(
                size=20,
                weight="bold"
            ),

            text_color=GREEN

        ).pack(

            anchor="w",

            padx=15,

            pady=(25, 10)

        )

        if not events:

            ctk.CTkLabel(

                frame,

                text="No timeline events available."

            ).pack(
                pady=10
            )

        for event in events:

            elapsed = format_duration(

                event["elapsed_seconds"]

            )

            ctk.CTkLabel(

                frame,

                text=(

                    f"{elapsed} | "

                    f"{event['event']}"

                ),

                wraplength=650,

                justify="left",

                text_color=MUTED

            ).pack(

                anchor="w",

                padx=15,

                pady=5

            )

    # =================================
    # ANALYTICS PAGE
    # =================================

    def show_analytics(self):

        self.clear_page("Analytics")

        self.heading(

            "Productivity Analytics",

            "Visualize your focus trends and "
            "study behaviour."

        )

        self.data_filter(
            self.show_analytics
        )

        today = date.today()

        start = today - timedelta(days=6)

        summary = get_summary(

            start,

            today,

            self.include_test.get()

        )

        cards = ctk.CTkFrame(

            self.content,

            fg_color="transparent"

        )

        cards.pack(
            fill="x"
        )

        for column in range(2):

            cards.grid_columnconfigure(

                column,

                weight=1

            )

        metrics = [

            (
                "Weekly sessions",
                summary["total_sessions"]
            ),

            (
                "Weekly average focus",
                format_percentage(
                    summary["average_focus"]
                )
            ),

            (
                "Weekly monitored time",
                format_duration(
                    summary["active_seconds"]
                )
            ),

            (
                "Weekly focused percentage",
                format_percentage(
                    summary["focus_percentage"]
                )
            )

        ]

        for index, (title, value) in enumerate(
            metrics
        ):

            self.metric_card(

                cards,

                title,

                value,

                index // 2,

                index % 2

            )

        ctk.CTkButton(

            self.content,

            text="Generate / Update Analytics Graphs",

            command=self.generate_graphs,

            height=45

        ).pack(

            fill="x",

            padx=12,

            pady=20

        )

        if summary["total_sessions"] == 0:

            ctk.CTkLabel(

                self.content,

                text="No study records for this period.",

                text_color=MUTED

            ).pack(
                pady=20
            )

            return

        suffix = (

            "_test"

            if self.include_test.get()

            else ""

        )

        graph_files = [

            (
                "Focus Score Trend",
                f"focus_trend{suffix}.png"
            ),

            (
                "Focused vs Distracted Time",
                f"study_time{suffix}.png"
            ),

            (
                "Warning Distribution",
                f"distractions{suffix}.png"
            ),

            (
                "Daily Warning Frequency",
                f"daily_warnings{suffix}.png"
            )

        ]

        for title, filename in graph_files:

            path = REPORT_DIR / filename

            panel = ctk.CTkFrame(

                self.content,

                fg_color=PANEL,

                corner_radius=12

            )

            panel.pack(

                fill="x",

                padx=12,

                pady=10

            )

            ctk.CTkLabel(

                panel,

                text=title,

                font=ctk.CTkFont(
                    size=19,
                    weight="bold"
                )

            ).pack(
                pady=15
            )

            if path.exists():

                try:

                    with Image.open(path) as source:

                        image = source.copy()

                    width = 650

                    height = int(

                        image.height

                        * width

                        / image.width

                    )

                    display_image = ctk.CTkImage(

                        light_image=image,

                        dark_image=image,

                        size=(width, height)

                    )

                    self.graph_images.append(
                        display_image
                    )

                    ctk.CTkLabel(

                        panel,

                        image=display_image,

                        text=""

                    ).pack(
                        pady=(0, 15)
                    )

                    ctk.CTkLabel(

                        panel,

                        text="Saved report - regenerate "
                             "after new sessions",

                        text_color=MUTED

                    ).pack(
                        pady=(0, 10)
                    )

                except Exception as error:

                    ctk.CTkLabel(

                        panel,

                        text=str(error),

                        text_color=RED

                    ).pack(
                        pady=15
                    )

            else:

                ctk.CTkLabel(

                    panel,

                    text="Generate graphs to display "
                         "this report.",

                    text_color=MUTED

                ).pack(
                    pady=20
                )

    def generate_graphs(self):

        if self.graph_process is not None:

            messagebox.showinfo(

                "Analytics",

                "Graphs are already being generated."

            )

            return

        arguments = [

            sys.executable,

            str(BASE_DIR / "graphs.py"),

            "--no-show",

            "--days",

            "7"

        ]

        if self.include_test.get():

            arguments.append("--include-test")

        try:

            environment = os.environ.copy()

            environment["MPLBACKEND"] = "Agg"

            self.graph_process = subprocess.Popen(

                arguments,

                cwd=str(BASE_DIR),

                env=environment,

                stdout=subprocess.PIPE,

                stderr=subprocess.STDOUT,

                text=True,

                encoding="utf-8",

                errors="replace",

                creationflags=(

                    getattr(
                        subprocess,
                        "CREATE_NO_WINDOW",
                        0
                    )

                    if os.name == "nt"

                    else 0

                )

            )

            self.status_var.set(
                "Generating analytics..."
            )

            threading.Thread(

                target=self.wait_for_graphs,

                args=(self.graph_process,),

                daemon=True

            ).start()

        except Exception as error:

            self.graph_process = None

            messagebox.showerror(

                "Analytics Error",

                str(error)

            )

    def wait_for_graphs(self, process):

        try:

            output, _ = process.communicate()

            self.output_queue.put(

                (

                    "graphs_finished",

                    (
                        process.returncode == 0,
                        output.strip()
                    )

                )

            )

        except Exception as error:

            self.output_queue.put(

                (
                    "graphs_finished",
                    (False, str(error))
                )

            )

    # =================================
    # RECOMMENDATIONS
    # =================================

    def show_recommendations(self):

        self.clear_page("Recommendations")

        self.heading(

            "Personalized Recommendations",

            "Suggestions based on your recent "
            "recorded study behaviour."

        )

        self.data_filter(
            self.show_recommendations
        )

        advice = generate_recommendations(

            self.include_test.get()

        )

        for index, message in enumerate(

            advice,

            start=1

        ):

            panel = ctk.CTkFrame(

                self.content,

                fg_color=PANEL,

                corner_radius=12

            )

            panel.pack(

                fill="x",

                padx=12,

                pady=8

            )

            ctk.CTkLabel(

                panel,

                text=f"Recommendation {index}",

                font=ctk.CTkFont(
                    size=18,
                    weight="bold"
                ),

                text_color=GREEN

            ).pack(

                anchor="w",

                padx=20,

                pady=(18, 5)

            )

            ctk.CTkLabel(

                panel,

                text=message,

                font=ctk.CTkFont(size=15),

                wraplength=680,

                justify="left"

            ).pack(

                anchor="w",

                padx=20,

                pady=(0, 20)

            )

    # =================================
    # ABOUT PAGE
    # =================================

    def show_about(self):

        self.clear_page("About")

        self.heading(

            "About FocusGuard",

            "An AI-powered intelligent study monitoring "
            "and personalized productivity assistant."

        )

        sections = {

            "Project Objective":

                "FocusGuard helps students monitor "
                "study behaviour, identify possible "
                "distractions and develop consistent "
                "productivity habits.",

            "Computer Vision":

                "MediaPipe facial landmarks, OpenCV "
                "head pose estimation and EfficientDet "
                "phone detection.",

            "Intelligent Monitoring":

                "Eye closure, face absence, head "
                "direction, gaze, possible yawning, "
                "estimated fatigue and phone presence.",

            "Productivity Features":

                "Pomodoro timer, focus streaks, "
                "adaptive voice warnings, smart break "
                "recommendations and distraction timeline.",

            "Database and Analytics":

                "SQLite relational storage, CSV backups, "
                "daily and weekly statistics, analytical "
                "graphs and rule-based recommendations.",

            "Privacy":

                "Webcam processing occurs locally. "
                "The current application stores session "
                "statistics and event records rather "
                "than webcam recordings.",

            "Limitations":

                "Focus scores and fatigue estimates "
                "are heuristic indicators. Looking away "
                "does not necessarily mean distraction. "
                "Phone presence does not prove phone use. "
                "The system is not a medical diagnostic tool.",

            "Technologies":

                "Python, OpenCV, MediaPipe, NumPy, "
                "SQLite, Matplotlib, pyttsx3, "
                "CustomTkinter and Pillow."

        }

        for title, description in sections.items():

            panel = ctk.CTkFrame(

                self.content,

                fg_color=PANEL,

                corner_radius=12

            )

            panel.pack(

                fill="x",

                padx=12,

                pady=8

            )

            ctk.CTkLabel(

                panel,

                text=title,

                font=ctk.CTkFont(
                    size=19,
                    weight="bold"
                ),

                text_color=GREEN

            ).pack(

                anchor="w",

                padx=20,

                pady=(15, 5)

            )

            ctk.CTkLabel(

                panel,

                text=description,

                wraplength=680,

                justify="left",

                font=ctk.CTkFont(size=14)

            ).pack(

                anchor="w",

                padx=20,

                pady=(0, 15)

            )

    # =================================
    # SAFE APPLICATION EXIT
    # =================================

    def on_close(self):

        if self.study_running():

            messagebox.showwarning(

                "Active Study Session",

                "A study session is still running.\n\n"

                "Press Q in the monitoring window "
                "to save your session before closing "
                "FocusGuard."

            )

            return

        if self.graph_process is not None:

            messagebox.showinfo(

                "Please Wait",

                "Analytics graphs are being generated."

            )

            return

        if messagebox.askyesno(

            "Exit FocusGuard",

            "Do you want to close FocusGuard?"

        ):

            self.closing = True

            self.destroy()


if __name__ == "__main__":

    app = FocusGuardApp()

    app.mainloop()
