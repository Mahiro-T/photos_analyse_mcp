import logging
import numpy as np
from PIL import Image

try:
    import torch
    import open_clip
    HAVE_CLIP = True
except ImportError:
    HAVE_CLIP = False

logger = logging.getLogger(__name__)

class ImageEmbedder:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ImageEmbedder, cls).__new__(cls)
            cls._instance.model = None
            cls._instance.preprocess = None
            cls._instance.device = 'cpu'
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        import os
        if not HAVE_CLIP or os.environ.get("MCP_DISABLE_ML") == "1":
            logger.warning("open_clip disabled or not found, using dummy embeddings")
            return

        try:
            # Load a small model
            model_name = 'ViT-B-32'
            pretrained = 'laion2b_s34b_b79k'
            self.model, _, self.preprocess = open_clip.create_model_and_transforms(
                model_name, pretrained=pretrained
            )
            self.model.eval()
        except Exception as e:
            logger.error(f"Failed to load CLIP model: {e}")
            self.model = None

    def get_embedding(self, image_path: str) -> np.ndarray:
        if self.model is None:
            # Dummy embedding (512 dim)
            return np.random.rand(512).astype(np.float32)

        try:
            image = self.preprocess(Image.open(image_path)).unsqueeze(0)
            with torch.no_grad():
                features = self.model.encode_image(image)
                features /= features.norm(dim=-1, keepdim=True)
                return features.cpu().numpy()[0]
        except Exception as e:
            logger.error(f"Error embedding {image_path}: {e}")
            return np.random.rand(512).astype(np.float32)

def get_image_embedding(path: str) -> np.ndarray:
    embedder = ImageEmbedder()
    return embedder.get_embedding(path)
