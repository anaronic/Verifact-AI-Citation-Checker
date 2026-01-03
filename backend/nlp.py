from sentence_transformers import SentenceTransformer, util
import nltk

nltk.download("punkt")

_model = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed(text: str):
    model = get_model()
    return model.encode(text, convert_to_tensor=True)


def similarity(a: str, b: str) -> float:
    return float(util.cos_sim(embed(a), embed(b)))
