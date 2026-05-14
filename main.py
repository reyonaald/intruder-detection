from ultralytics import YOLO
import customtkinter as ctk
import cv2
import threading
import time
import os
from datetime import datetime
from tkinter import filedialog
from PIL import Image, ImageTk

# =========================
# APP SETTINGS
# =========================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# =========================
# LOAD YOLO MODEL
# =========================

model = YOLO("yolo11n.pt")

# =========================
# CREATE SNAPSHOT FOLDER
# =========================

if not os.path.exists("intruder_snapshots"):
    os.makedirs("intruder_snapshots")

# =========================
# GLOBAL VARIABLES
# =========================

running = False
intruder_count = 0
snapshot_count = 0
last_save_time = 0
current_frame = None
video_source = 0

# Tracks already-counted people
tracked_ids = set()

# Restricted zone
zone_x1 = 180
zone_y1 = 100
zone_x2 = 500
zone_y2 = 400

# =========================
# DETECTION FUNCTION
# =========================

def detect_intruder():

    global running
    global intruder_count
    global snapshot_count
    global last_save_time
    global current_frame

    cap = cv2.VideoCapture(video_source)

    while running:

        ret, frame = cap.read()

        if not ret:
            break

        current_frame = frame.copy()

        # =========================
        # YOLO TRACKING
        # =========================

        results = model.track(frame, persist=True)

        # Draw restricted zone
        cv2.rectangle(frame,
                      (zone_x1, zone_y1),
                      (zone_x2, zone_y2),
                      (255, 105, 180),
                      3)

        cv2.putText(frame,
                    "RESTRICTED ZONE",
                    (zone_x1, zone_y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 105, 180),
                    2)

        # =========================
        # PERSON DETECTION
        # =========================

        for result in results:

            if result.boxes.id is not None:

                boxes = result.boxes.xyxy.cpu().numpy()
                classes = result.boxes.cls.cpu().numpy()
                ids = result.boxes.id.cpu().numpy()

                for box, cls, obj_id in zip(boxes, classes, ids):

                    # PERSON ONLY
                    if int(cls) == 0:

                        x1, y1, x2, y2 = box

                        cx = (x1 + x2) / 2
                        cy = (y1 + y2) / 2

                        # Person box
                        cv2.rectangle(frame,
                                      (int(x1), int(y1)),
                                      (int(x2), int(y2)),
                                      (255, 182, 193),
                                      2)

                        cv2.putText(frame,
                                    f"ID {int(obj_id)}",
                                    (int(x1), int(y1) - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6,
                                    (255, 182, 193),
                                    2)

                        # =========================
                        # INTRUDER CHECK
                        # =========================

                        if zone_x1 < cx < zone_x2 and zone_y1 < cy < zone_y2:

                            cv2.putText(frame,
                                        "INTRUDER DETECTED",
                                        (40, 60),
                                        cv2.FONT_HERSHEY_SIMPLEX,
                                        1,
                                        (0, 0, 255),
                                        3)

                            status_label.configure(
                                text="ALERT ACTIVE",
                                text_color="#ff4d6d"
                            )

                            # Count ONLY ONCE
                            if obj_id not in tracked_ids:

                                tracked_ids.add(obj_id)

                                intruder_count += 1

                                intruder_value.configure(
                                    text=str(intruder_count)
                                )

                                alert_box.configure(
                                    text=f"⚠ Intruder ID {int(obj_id)} detected"
                                )

                                current_time = time.time()

                                # Save image
                                filename = f"intruder_snapshots/intruder_{int(current_time)}.jpg"

                                cv2.imwrite(filename, frame)

                                snapshot_count += 1

                                snapshot_value.configure(
                                    text=str(snapshot_count)
                                )

                        else:

                            # Remove ID after leaving zone
                            if obj_id in tracked_ids:
                                tracked_ids.remove(obj_id)

        # =========================
        # SHOW VIDEO INSIDE UI
        # =========================

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        img = Image.fromarray(rgb_frame)

        img = img.resize((850, 450))

        tk_image = ImageTk.PhotoImage(img)

        video_label.configure(image=tk_image)
        video_label.image = tk_image

    cap.release()

    status_label.configure(
        text="SYSTEM IDLE",
        text_color="#d8b4fe"
    )

# =========================
# START CAMERA
# =========================

def start_detection():

    global running
    global video_source

    if not running:

        video_source = 0

        running = True

        status_label.configure(
            text="LIVE CAMERA ACTIVE",
            text_color="#4ade80"
        )

        thread = threading.Thread(target=detect_intruder)
        thread.start()

# =========================
# UPLOAD VIDEO
# =========================

def upload_video():

    global running
    global video_source

    filepath = filedialog.askopenfilename(
        filetypes=[("Video Files", "*.mp4 *.avi *.mov")]
    )

    if filepath:

        video_source = filepath

        running = True

        status_label.configure(
            text="VIDEO ANALYSIS RUNNING",
            text_color="#60a5fa"
        )

        thread = threading.Thread(target=detect_intruder)
        thread.start()

# =========================
# STOP DETECTION
# =========================

def stop_detection():

    global running

    running = False

    status_label.configure(
        text="SYSTEM STOPPED",
        text_color="#facc15"
    )

# =========================
# TAKE SNAPSHOT
# =========================

def take_snapshot():

    global current_frame
    global snapshot_count

    if current_frame is not None:

        filename = f"intruder_snapshots/manual_{int(time.time())}.jpg"

        cv2.imwrite(filename, current_frame)

        snapshot_count += 1

        snapshot_value.configure(text=str(snapshot_count))

        alert_box.configure(
            text="📸 Snapshot captured successfully"
        )

# =========================
# RESET STATS
# =========================

def reset_stats():

    global intruder_count
    global snapshot_count
    global tracked_ids

    intruder_count = 0
    snapshot_count = 0

    tracked_ids.clear()

    intruder_value.configure(text="0")
    snapshot_value.configure(text="0")

    alert_box.configure(text="System reset completed")

# =========================
# CLOCK
# =========================

def update_clock():

    now = datetime.now().strftime("%I:%M:%S %p")

    time_label.configure(text=now)

    app.after(1000, update_clock)

# =========================
# MAIN WINDOW
# =========================

app = ctk.CTk()

app.geometry("1450x860")
app.title("AI Intruder Detection System")
app.configure(fg_color="#f4d6dc")

# =========================
# SIDEBAR
# =========================

sidebar = ctk.CTkFrame(app,
                       width=90,
                       corner_radius=30,
                       fg_color="#5b1125")

sidebar.pack(side="left",
             fill="y",
             padx=15,
             pady=15)

logo = ctk.CTkLabel(sidebar,
                    text="🛡",
                    font=("Arial", 34))

logo.pack(pady=(30, 40))

sidebar_buttons = [
    ("📹", start_detection),
    ("🎞", upload_video),
    ("📸", take_snapshot),
    ("🛑", stop_detection),
    ("🔄", reset_stats)
]

for icon, cmd in sidebar_buttons:

    btn = ctk.CTkButton(sidebar,
                        text=icon,
                        command=cmd,
                        width=55,
                        height=55,
                        corner_radius=18,
                        fg_color="#7a1631",
                        hover_color="#a11d45",
                        font=("Arial", 24))

    btn.pack(pady=12)

# =========================
# MAIN FRAME
# =========================

main_frame = ctk.CTkFrame(app,
                          fg_color="#6e1f35",
                          corner_radius=35)

main_frame.pack(side="left",
                fill="both",
                expand=True,
                padx=(0, 15),
                pady=15)

# =========================
# HEADER
# =========================

header = ctk.CTkFrame(main_frame,
                      fg_color="transparent")

header.pack(fill="x",
            padx=30,
            pady=25)

heading = ctk.CTkLabel(header,
                       text="AI Intruder Detection",
                       font=("Poppins", 32, "bold"),
                       text_color="#fff1f2")

heading.pack(side="left")

time_label = ctk.CTkLabel(header,
                          text="",
                          font=("Poppins", 18),
                          text_color="#ffd6e0")

time_label.pack(side="right")

update_clock()

# =========================
# CAMERA SECTION
# =========================

camera_frame = ctk.CTkFrame(main_frame,
                            fg_color="#4a1021",
                            corner_radius=30)

camera_frame.pack(fill="x",
                  padx=30,
                  pady=10)

camera_title = ctk.CTkLabel(camera_frame,
                            text="🔴 LIVE SURVEILLANCE FEED",
                            font=("Poppins", 20, "bold"),
                            text_color="#ffe4ec")

camera_title.pack(anchor="w",
                  padx=25,
                  pady=20)

fake_feed = ctk.CTkFrame(camera_frame,
                         fg_color="#2b0a13",
                         corner_radius=25,
                         height=500)

fake_feed.pack(fill="both",
               padx=25,
               pady=(0, 20),
               expand=True)

video_label = ctk.CTkLabel(fake_feed, text="")
video_label.pack(expand=True,
                 fill="both",
                 padx=15,
                 pady=15)

# =========================
# ALERT BOX
# =========================

alert_box = ctk.CTkLabel(main_frame,
                         text="System ready for monitoring",
                         font=("Poppins", 16),
                         fg_color="#4a1021",
                         corner_radius=15,
                         height=50,
                         text_color="#ffe4ec")

alert_box.pack(fill="x",
               padx=30,
               pady=10)

# =========================
# CONTROL BUTTONS
# =========================

controls = ctk.CTkFrame(main_frame,
                        fg_color="transparent")

controls.pack(fill="x",
              padx=30,
              pady=10)

buttons = [
    ("▶ Start Camera", start_detection, "#ff4d8d"),
    ("🎞 Upload Video", upload_video, "#8b5cf6"),
    ("📸 Snapshot", take_snapshot, "#f97316"),
    ("🛑 Stop", stop_detection, "#ffe4ec")
]

for text, cmd, color in buttons:

    text_color = "#5b1125" if color == "#ffe4ec" else "white"

    btn = ctk.CTkButton(controls,
                        text=text,
                        command=cmd,
                        width=200,
                        height=60,
                        corner_radius=20,
                        fg_color=color,
                        hover_color="#a11d45",
                        text_color=text_color,
                        font=("Poppins", 16, "bold"))

    btn.pack(side="left", padx=10)

# =========================
# BOTTOM SECTION
# =========================

bottom = ctk.CTkFrame(main_frame,
                      fg_color="transparent")

bottom.pack(fill="both",
            expand=True,
            padx=30,
            pady=15)

# LEFT PANEL

left_panel = ctk.CTkFrame(bottom,
                          fg_color="#4a1021",
                          corner_radius=30)

left_panel.pack(side="left",
                fill="both",
                expand=True,
                padx=(0, 15))

status_title = ctk.CTkLabel(left_panel,
                            text="SYSTEM STATUS",
                            font=("Poppins", 18, "bold"),
                            text_color="#ffd6e0")

status_title.pack(anchor="w",
                  padx=25,
                  pady=(25, 10))

status_label = ctk.CTkLabel(left_panel,
                            text="SYSTEM IDLE",
                            font=("Poppins", 28, "bold"),
                            text_color="#d8b4fe")

status_label.pack(anchor="w",
                  padx=25)

# RIGHT PANEL

right_panel = ctk.CTkFrame(bottom,
                           width=320,
                           fg_color="#4a1021",
                           corner_radius=30)

right_panel.pack(side="right",
                 fill="y")

stats_title = ctk.CTkLabel(right_panel,
                           text="SYSTEM STATS",
                           font=("Poppins", 20, "bold"),
                           text_color="#ffe4ec")

stats_title.pack(pady=25)

# Intruder Card

intruder_card = ctk.CTkFrame(right_panel,
                             fg_color="#6e1f35",
                             corner_radius=20)

intruder_card.pack(fill="x",
                   padx=20,
                   pady=10)

intruder_text = ctk.CTkLabel(intruder_card,
                             text="INTRUDERS",
                             font=("Poppins", 16),
                             text_color="#ffd6e0")

intruder_text.pack(pady=(15, 5))

intruder_value = ctk.CTkLabel(intruder_card,
                              text="0",
                              font=("Poppins", 40, "bold"),
                              text_color="#ffffff")

intruder_value.pack(pady=(0, 15))

# Snapshot Card

snapshot_card = ctk.CTkFrame(right_panel,
                             fg_color="#6e1f35",
                             corner_radius=20)

snapshot_card.pack(fill="x",
                   padx=20,
                   pady=10)

snapshot_text = ctk.CTkLabel(snapshot_card,
                             text="SNAPSHOTS",
                             font=("Poppins", 16),
                             text_color="#ffd6e0")

snapshot_text.pack(pady=(15, 5))

snapshot_value = ctk.CTkLabel(snapshot_card,
                              text="0",
                              font=("Poppins", 40, "bold"),
                              text_color="#ffffff")

snapshot_value.pack(pady=(0, 15))

app.mainloop()