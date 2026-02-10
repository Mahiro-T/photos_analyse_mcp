import os
import time
from datetime import datetime
from PIL import Image, ExifTags
import cv2

def get_decimal_from_dms(dms, ref):
    degrees = dms[0]
    minutes = dms[1]
    seconds = dms[2]

    decimal = float(degrees) + float(minutes) / 60 + float(seconds) / 3600

    if ref in ['S', 'W']:
        decimal = -decimal
    return decimal

def get_gps_from_exif(exif):
    if not exif:
        return None, None

    gps_info = exif.get(34853) # GPSInfo tag
    if not gps_info:
        # Some cameras put GPS info in other tags or structure differently
        # For simplicity, handle standard Exif only
        return None, None

    lat = None
    lon = None

    # GPSLatitude 2, GPSLatitudeRef 1
    # GPSLongitude 4, GPSLongitudeRef 3
    if 2 in gps_info and 1 in gps_info:
        lat = get_decimal_from_dms(gps_info[2], gps_info[1])
    if 4 in gps_info and 3 in gps_info:
        lon = get_decimal_from_dms(gps_info[4], gps_info[3])

    return lat, lon

def get_creation_date(exif, path):
    # Try DateTimeOriginal (36867), then DateTimeDigitized (36868), then DateTime (306)
    date_str = None
    if exif:
        date_str = exif.get(36867) or exif.get(36868) or exif.get(306)

    if date_str:
        try:
            return datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S').timestamp()
        except:
            pass

    # Fallback to file creation time
    return os.path.getctime(path)

def analyze_file_metadata(path: str):
    ext = os.path.splitext(path)[1].lower()
    meta = {
        'created_ts': os.path.getctime(path), # default
        'gps_lat': None,
        'gps_lon': None,
        'duration_sec': 0.0,
        'type': 'unknown'
    }

    if ext in ['.jpg', '.jpeg', '.png', '.webp']:
        meta['type'] = 'photo'
        try:
            with Image.open(path) as img:
                exif = img._getexif()
                ts = get_creation_date(exif, path)
                lat, lon = get_gps_from_exif(exif)
                meta['created_ts'] = ts
                meta['gps_lat'] = lat
                meta['gps_lon'] = lon
        except Exception as e:
            # print(f"Error reading exif for {path}: {e}")
            pass

    elif ext in ['.mp4', '.mov', '.avi', '.mkv']:
        meta['type'] = 'video'
        try:
            cap = cv2.VideoCapture(path)
            if cap.isOpened():
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                if fps > 0:
                    meta['duration_sec'] = frame_count / fps

                # Try to get creation time from video metadata is hard with opencv
                # Usually we rely on file modification time or use ffmpeg
                # For now stick to file ctime
            cap.release()
        except Exception as e:
            # print(f"Error reading video for {path}: {e}")
            pass

    return meta
