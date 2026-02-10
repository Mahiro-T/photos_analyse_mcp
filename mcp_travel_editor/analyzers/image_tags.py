import logging
from typing import List
import json

try:
    from ultralytics import YOLO
    HAVE_YOLO = True
except ImportError:
    HAVE_YOLO = False

logger = logging.getLogger(__name__)

class ImageTagger:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ImageTagger, cls).__new__(cls)
            cls._instance.model = None
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        import os
        if not HAVE_YOLO or os.environ.get("MCP_DISABLE_ML") == "1":
            logger.warning("ultralytics disabled or not found, using dummy tags")
            return

        try:
            # Auto-downloads 'yolov8n.pt'
            self.model = YOLO("yolov8n.pt")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            self.model = None

    def get_tags(self, image_path: str) -> List[str]:
        if self.model is None:
            return ["dummy_tag", "scenery"]

        try:
            results = self.model(image_path, verbose=False)
            tags = set()
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    name = self.model.names[cls_id]
                    tags.add(name)
            return list(tags)
        except Exception as e:
            logger.error(f"Error tagging {image_path}: {e}")
            return ["error"]

def get_image_tags(path: str) -> List[str]:
    tagger = ImageTagger()
    return tagger.get_tags(path)
