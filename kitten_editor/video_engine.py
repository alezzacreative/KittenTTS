import os
from moviepy import VideoFileClip, ColorClip, TextClip
from PIL import Image
import numpy as np

class VideoEngine:
    def __init__(self):
        self.clip = None
        self.file_path = None

    def load_video(self, file_path):
        """Loads a video file."""
        if self.clip:
            self.clip.close()

        try:
            self.clip = VideoFileClip(file_path)
            self.file_path = file_path
            return True
        except Exception as e:
            print(f"Error loading video: {e}")
            self.clip = None
            return False

    def get_duration(self):
        """Returns duration in seconds."""
        if self.clip:
            return self.clip.duration
        return 0

    def get_frame_at(self, t):
        """Returns a numpy array representing the frame at time t."""
        if self.clip:
            # Ensure t is within bounds
            t = max(0, min(t, self.clip.duration))
            try:
                return self.clip.get_frame(t)
            except Exception as e:
                print(f"Error getting frame at {t}: {e}")
                return None
        return None

    def export_video(self, output_path, start_time=0, end_time=None):
        """Exports a segment of the video."""
        if not self.clip:
            return False

        if end_time is None:
            end_time = self.clip.duration

        try:
            # Use subclipped based on moviepy v2.2.1
            subclip = self.clip.subclipped(start_time, end_time)
            subclip.write_videofile(output_path, codec="libx264", audio_codec="aac")
            subclip.close()
            return True
        except Exception as e:
            print(f"Error exporting video: {e}")
            return False

    def close(self):
        """Release resources."""
        if self.clip:
            self.clip.close()
            self.clip = None

    @staticmethod
    def create_dummy_video(filename, duration=5, size=(640, 480), color=(255, 0, 0)):
        """Creates a simple color video for testing."""
        try:
            clip = ColorClip(size=size, color=color, duration=duration)
            clip.fps = 24
            clip.write_videofile(filename, codec="libx264", fps=24)
            clip.close()
            return True
        except Exception as e:
            print(f"Error creating dummy video: {e}")
            return False
