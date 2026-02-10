import cv2
import numpy as np
from typing import List, Tuple

def get_video_shots(video_path: str, threshold: float = 0.85) -> List[Tuple[float, float]]:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return []

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        return []

    shots = []
    prev_hist = None
    start_frame = 0
    frame_idx = 0

    # Pre-allocate histogram arrays for speed? No need in python

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Resize for speed?
        # frame = cv2.resize(frame, (200, 150))

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # Calculate histogram on Hue channel
        hist = cv2.calcHist([hsv], [0], None, [16], [0, 180])
        cv2.normalize(hist, hist, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)

        if prev_hist is not None:
            score = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)

            if score < threshold:
                # Potential cut
                end_frame = frame_idx
                duration = (end_frame - start_frame) / fps

                # If shot is long enough, emit it
                if duration >= 0.5:
                    start_sec = start_frame / fps
                    end_sec = end_frame / fps
                    shots.append((start_sec, end_sec))
                    start_frame = frame_idx
                else:
                    # Too short, treat as noise/flash, merge into current shot
                    # So we DO NOT update start_frame, effectively extending the shot
                    pass

        prev_hist = hist
        frame_idx += 1

    # Last shot
    end_frame = frame_idx
    if end_frame > start_frame:
        start_sec = start_frame / fps
        end_sec = end_frame / fps
        shots.append((start_sec, end_sec))

    cap.release()
    return shots
