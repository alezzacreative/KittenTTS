import sys
import os
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel, QSlider, QFileDialog, QMessageBox, QStyle, QProgressBar)
from PySide6.QtCore import Qt, QTimer, QTime, QThread, Signal
from PySide6.QtGui import QImage, QPixmap, QIcon, QAction

from kitten_editor.video_engine import VideoEngine

class ExportThread(QThread):
    finished_signal = Signal(bool, str)

    def __init__(self, engine, output_path, start, end):
        super().__init__()
        self.engine = engine
        self.output_path = output_path
        self.start_time = start
        self.end_time = end

    def run(self):
        success = self.engine.export_video(self.output_path, self.start_time, self.end_time)
        self.finished_signal.emit(success, self.output_path)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kitten Editor - Video Editor")
        self.resize(1000, 700)

        self.engine = VideoEngine()
        self.playing = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)

        self.init_ui()

    def init_ui(self):
        # Menu Bar
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("File")

        open_action = QAction("Open Video", self)
        open_action.triggered.connect(self.open_video)
        file_menu.addAction(open_action)

        export_action = QAction("Export Video", self)
        export_action.triggered.connect(self.export_video)
        file_menu.addAction(export_action)

        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Video Preview
        self.video_label = QLabel("No Video Loaded")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background-color: black; color: white; font-size: 16px;")
        self.video_label.setMinimumSize(640, 360)
        main_layout.addWidget(self.video_label, stretch=3)

        # Timeline
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.sliderPressed.connect(self.slider_pressed)
        self.slider.sliderReleased.connect(self.slider_released)
        self.slider.valueChanged.connect(self.slider_changed)
        main_layout.addWidget(self.slider)

        # Time Label
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.time_label)

        # Controls
        controls_layout = QHBoxLayout()

        self.play_button = QPushButton()
        self.play_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.play_button.clicked.connect(self.toggle_play)
        self.play_button.setEnabled(False)
        controls_layout.addWidget(self.play_button)

        self.cut_start_btn = QPushButton("Set Start")
        self.cut_start_btn.clicked.connect(self.set_cut_start)
        self.cut_start_btn.setEnabled(False)
        controls_layout.addWidget(self.cut_start_btn)

        self.cut_end_btn = QPushButton("Set End")
        self.cut_end_btn.clicked.connect(self.set_cut_end)
        self.cut_end_btn.setEnabled(False)
        controls_layout.addWidget(self.cut_end_btn)

        main_layout.addLayout(controls_layout)

        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        # Status Bar
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Ready")

        self.cut_start_time = 0
        self.cut_end_time = None

    def open_video(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Video", "", "Video Files (*.mp4 *.avi *.mov *.mkv)")
        if file_path:
            if self.engine.load_video(file_path):
                self.video_label.setText("")
                duration = self.engine.get_duration()
                self.slider.setRange(0, int(duration * 100)) # Slider precision 0.01s
                self.cut_end_time = duration

                # Update UI
                self.play_button.setEnabled(True)
                self.cut_start_btn.setEnabled(True)
                self.cut_end_btn.setEnabled(True)
                self.status_bar.showMessage(f"Loaded: {os.path.basename(file_path)}")

                # Show first frame
                self.show_frame(0)

                # Set FPS for timer
                if self.engine.clip.fps:
                    self.timer.setInterval(int(1000 / self.engine.clip.fps))
                else:
                    self.timer.setInterval(33) # Fallback to ~30fps
            else:
                QMessageBox.critical(self, "Error", "Failed to load video.")

    def toggle_play(self):
        if self.playing:
            self.pause()
        else:
            self.play()

    def play(self):
        self.playing = True
        self.play_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPause))
        self.timer.start()

    def pause(self):
        self.playing = False
        self.play_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.timer.stop()

    def next_frame(self):
        current_val = self.slider.value()
        next_val = current_val + (self.timer.interval() / 10) # 100 units per second
        if next_val >= self.slider.maximum():
            self.slider.setValue(0)
            self.pause()
        else:
            self.slider.setValue(int(next_val))

    def slider_pressed(self):
        self.was_playing = self.playing
        if self.playing:
            self.pause()

    def slider_released(self):
        if hasattr(self, 'was_playing') and self.was_playing:
            self.play()

    def slider_changed(self, value):
        seconds = value / 100.0
        self.show_frame(seconds)
        self.update_time_label(seconds)

    def show_frame(self, t):
        frame = self.engine.get_frame_at(t)
        if frame is not None:
            height, width, channel = frame.shape
            bytes_per_line = 3 * width
            # Keep bytes reference alive
            frame_bytes = frame.tobytes()
            q_img = QImage(frame_bytes, width, height, bytes_per_line, QImage.Format.Format_RGB888)

            # Make a copy to ensure data persists after local variables go out of scope if needed,
            # though QPixmap.fromImage(q_img) creates a deep copy of the image data into the pixmap.
            pixmap = QPixmap.fromImage(q_img)

            # Scale to fit label while keeping aspect ratio
            scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.AspectRatioMode.KeepAspectRatio)
            self.video_label.setPixmap(scaled_pixmap)

    def update_time_label(self, current_seconds):
        total_seconds = self.engine.get_duration()

        cur_time_str = QTime(0, 0, 0).addSecs(int(current_seconds)).toString("mm:ss")
        tot_time_str = QTime(0, 0, 0).addSecs(int(total_seconds)).toString("mm:ss")

        self.time_label.setText(f"{cur_time_str} / {tot_time_str}")

    def set_cut_start(self):
        self.cut_start_time = self.slider.value() / 100.0
        self.status_bar.showMessage(f"Start cut set to {self.cut_start_time:.2f}s")

    def set_cut_end(self):
        self.cut_end_time = self.slider.value() / 100.0
        self.status_bar.showMessage(f"End cut set to {self.cut_end_time:.2f}s")

    def export_video(self):
        if not self.engine.clip:
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Export Video", "", "Video Files (*.mp4)")
        if file_path:
            if not file_path.endswith(".mp4"):
                file_path += ".mp4"

            self.status_bar.showMessage("Exporting... Please wait.")
            self.setEnabled(False) # Disable UI during export
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, 0) # Indeterminate mode

            # Start export thread
            self.export_thread = ExportThread(self.engine, file_path, self.cut_start_time, self.cut_end_time)
            self.export_thread.finished_signal.connect(self.on_export_finished)
            self.export_thread.start()

    def on_export_finished(self, success, file_path):
        self.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 100) # Reset

        if success:
            QMessageBox.information(self, "Success", "Video exported successfully!")
            self.status_bar.showMessage(f"Exported to {file_path}")
        else:
            QMessageBox.critical(self, "Error", "Failed to export video.")
            self.status_bar.showMessage("Export failed.")
