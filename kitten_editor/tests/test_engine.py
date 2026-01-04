import unittest
import os
from kitten_editor.video_engine import VideoEngine

class TestVideoEngine(unittest.TestCase):
    def setUp(self):
        self.engine = VideoEngine()
        self.test_video = "test_video.mp4"
        self.output_video = "output_video.mp4"

        # Create a dummy video for testing
        VideoEngine.create_dummy_video(self.test_video, duration=2)

    def tearDown(self):
        self.engine.close()
        if os.path.exists(self.test_video):
            os.remove(self.test_video)
        if os.path.exists(self.output_video):
            os.remove(self.output_video)

    def test_load_video(self):
        success = self.engine.load_video(self.test_video)
        self.assertTrue(success)
        self.assertAlmostEqual(self.engine.get_duration(), 2, delta=0.1)

    def test_get_frame(self):
        self.engine.load_video(self.test_video)
        frame = self.engine.get_frame_at(1.0)
        self.assertIsNotNone(frame)
        self.assertEqual(frame.shape, (480, 640, 3)) # Default size from create_dummy_video

    def test_export_video(self):
        self.engine.load_video(self.test_video)
        success = self.engine.export_video(self.output_video, start_time=0.5, end_time=1.5)
        self.assertTrue(success)
        self.assertTrue(os.path.exists(self.output_video))

if __name__ == '__main__':
    unittest.main()
