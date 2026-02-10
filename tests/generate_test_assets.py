import os
import cv2
import numpy as np
import time
from PIL import Image, ImageDraw

def generate_assets(output_dir: str = "test_data"):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    base_ts = time.time() - 86400 # start yesterday

    # 1. Create 10 Images
    for i in range(10):
        img = Image.new('RGB', (640, 480), color=(i*20, 100, 200))
        draw = ImageDraw.Draw(img)
        draw.text((10, 10), f"Image {i}", fill=(255, 255, 255))

        path = os.path.join(output_dir, f"img_{i:02d}.jpg")
        img.save(path)

        # Set mtime to simulate timeline
        ts = base_ts + i * 3600 # 1 hour gap
        os.utime(path, (ts, ts))

    # 2. Create 2 Videos
    for i in range(2):
        path = os.path.join(output_dir, f"vid_{i:02d}.mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(path, fourcc, 30.0, (640, 480))

        # Create 3 seconds of video
        # Shot 1: Red
        for _ in range(30):
            frame = np.full((480, 640, 3), (0, 0, 255), dtype=np.uint8)
            out.write(frame)
        # Shot 2: Green (cut)
        for _ in range(30):
            frame = np.full((480, 640, 3), (0, 255, 0), dtype=np.uint8)
            out.write(frame)
        # Shot 3: Blue (cut)
        for _ in range(30):
            frame = np.full((480, 640, 3), (255, 0, 0), dtype=np.uint8)
            out.write(frame)

        out.release()

        ts = base_ts + 10 * 3600 + i * 1800 # later in the day
        os.utime(path, (ts, ts))

    print(f"Generated assets in {output_dir}")

if __name__ == "__main__":
    generate_assets()
