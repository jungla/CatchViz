"""
Elasmobranch Species Identification Page for CatchViz.

Self-contained ONNX Runtime (int8) inference page with:
- Multi-angle photo upload & mobile quick camera capture.
- Low-memory ONNX Runtime session + PIL draft/EXIF handling for phone photos.
- Responsive layout: unchanged wide desktop layout, clean stacked UI on phones.
"""

import datetime
import gc
import io
import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
MODEL_DIR = ROOT_DIR / "elasmobranch_id"
MODEL_PATH = MODEL_DIR / "elasmobranch_mobilenet_int8.onnx"
META_PATH = MODEL_DIR / "metadata.json"

# Custom Styling (desktop unchanged; @media query adapts strictly for phones)
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1a365d;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #4a5568;
        margin-bottom: 1.5rem;
    }
    .pred-card {
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1.5rem;
        border-left: 6px solid #2b6cb0;
        background-color: #f7fafc;
    }
    .pred-title {
        font-size: 1.8rem;
        font-weight: 800;
        font-style: italic;
        margin-bottom: 0.4rem;
    }
    .tier-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
    }
    .tier-high {
        background-color: #c6f6d5;
        color: #22543d;
    }
    .tier-mod {
        background-color: #feebc8;
        color: #744210;
    }
    .tier-low {
        background-color: #fed7d7;
        color: #742a2a;
    }

    /* Hide Quick Camera tab bar on desktop; show only clean file uploader */
    @media (min-width: 641px) {
        [data-testid="stTabs"] [role="tablist"],
        [data-testid="stTabs"] [role="tabpanel"]:nth-of-type(2) {
            display: none !important;
        }
    }

    /* Mobile-only adjustments (does not affect desktop) */
    @media (max-width: 640px) {
        .desktop-upload-header {
            display: none !important;
        }
        .block-container {
            padding-top: 1rem !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-bottom: 2rem !important;
        }
        .main-header {
            font-size: 1.45rem !important;
            line-height: 1.25;
        }
        .sub-header {
            font-size: 0.9rem !important;
            margin-bottom: 1rem !important;
        }
        .pred-card {
            padding: 1rem !important;
            margin-bottom: 1rem !important;
        }
        .pred-title {
            font-size: 1.35rem !important;
        }
        .stButton > button {
            min-height: 2.8rem;
            width: 100%;
            font-size: 1rem;
        }
        [data-testid="stFileUploaderDropzone"] {
            padding: 1rem 0.75rem !important;
        }
    }
</style>
""", unsafe_allow_html=True)


class ElasmobranchClassifier:
    """Lightweight, low-RAM ONNX Runtime classifier for sharks & rays."""

    def __init__(self, model_path: Path, meta_path: Path):
        if not model_path.exists():
            raise FileNotFoundError(f"ONNX model not found at: {model_path}")
        if not meta_path.exists():
            raise FileNotFoundError(f"Metadata file not found at: {meta_path}")

        with open(meta_path, "r", encoding="utf-8") as f:
            self.meta = json.load(f)

        self.species_list: List[str] = self.meta["species_list"]
        self.img_size: int = int(self.meta["input_size"][1])
        self.mean = np.array(self.meta["normalization"]["mean"], dtype=np.float32)
        self.std = np.array(self.meta["normalization"]["std"], dtype=np.float32)
        self.temperature: float = float(self.meta.get("temperature", 1.0))

        opts = ort.SessionOptions()
        opts.enable_cpu_mem_arena = False
        opts.enable_mem_pattern = False
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1

        self.session = ort.InferenceSession(
            str(model_path), opts, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name

    def _preprocess(self, image: Image.Image) -> np.ndarray:
        img_rgb = image.convert("RGB").resize((self.img_size, self.img_size), Image.BILINEAR)
        arr = np.asarray(img_rgb, dtype=np.float32) / 255.0
        norm = (arr - self.mean) / self.std
        chw = np.transpose(norm, (2, 0, 1))
        return np.expand_dims(chw, axis=0).astype(np.float32)

    def _ensure_probabilities(self, probs_batch: np.ndarray) -> np.ndarray:
        if probs_batch.ndim == 1:
            probs_batch = probs_batch[np.newaxis, :]
        # Check if outputs are already valid probabilities
        row_sums = np.sum(probs_batch, axis=1)
        if np.all(probs_batch >= 0.0) and np.all(probs_batch <= 1.0) and np.allclose(row_sums, 1.0, atol=1e-2):
            return probs_batch
        # Fallback: temperature-scaled softmax
        scaled = probs_batch / max(self.temperature, 1e-6)
        shifted = scaled - np.max(scaled, axis=1, keepdims=True)
        exp_v = np.exp(shifted)
        return exp_v / np.sum(exp_v, axis=1, keepdims=True)

    def predict(
        self,
        images: List[Image.Image],
        top_k: int = 3,
        high_conf_thresh: float = 0.80,
        mod_conf_thresh: float = 0.60,
    ) -> Dict[str, Any]:
        batch = np.concatenate([self._preprocess(im) for im in images], axis=0).astype(np.float32)
        outputs = self.session.run(None, {self.input_name: batch})
        probs_batch = self._ensure_probabilities(outputs[0].astype(np.float32))

        del batch, outputs
        gc.collect()

        mean_probs = np.mean(probs_batch, axis=0) if probs_batch.shape[0] > 1 else probs_batch[0]
        sorted_indices = np.argsort(mean_probs)[::-1]

        top_results = []
        for idx in sorted_indices[:top_k]:
            conf = float(mean_probs[idx])
            top_results.append({
                "species": self.species_list[int(idx)],
                "confidence": conf,
                "confidence_pct": f"{conf * 100:.1f}%",
            })

        top1 = top_results[0]
        top1_conf = top1["confidence"]

        if top1_conf >= high_conf_thresh:
            tier = "High Confidence"
        elif top1_conf >= mod_conf_thresh:
            tier = "Moderate Confidence"
        else:
            tier = "Uncertain"

        return {
            "top_species": top1["species"],
            "top_confidence": top1_conf,
            "confidence_tier": tier,
            "top_k": top_results,
            "num_photos_analyzed": len(images),
        }


def open_mobile_safe_image(raw_bytes: bytes) -> Image.Image:
    """Decode large phone photos safely with draft downsampling and EXIF auto-rotation."""
    img = Image.open(io.BytesIO(raw_bytes))
    img.draft("RGB", (512, 512))
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def get_model_info():
    mtime = MODEL_PATH.stat().st_mtime if MODEL_PATH.exists() else 0.0
    size_mb = MODEL_PATH.stat().st_size / (1024 * 1024) if MODEL_PATH.exists() else 0.0
    meta = {}
    if META_PATH.exists():
        try:
            with open(META_PATH, "r", encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            pass
    return mtime, size_mb, meta


@st.cache_resource
def load_classifier(mtime_timestamp: float) -> ElasmobranchClassifier:
    """Cache ONNX session across reruns; auto-refreshes if the model file changes."""
    return ElasmobranchClassifier(MODEL_PATH, META_PATH)


def main():
    st.markdown('<div class="main-header">🦈 Elasmobranch Species Identification</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Sharks & Rays Identification • Multi-Angle ONNX Model</div>', unsafe_allow_html=True)

    model_mtime, model_size_mb, model_meta = get_model_info()

    try:
        classifier = load_classifier(model_mtime)
    except Exception as e:
        st.error(f"Error loading model: {e}")
        return

    # Sidebar controls
    with st.sidebar:
        st.header("⚙️ Active Model Status")
        st.success("**Live Model Loaded**")
        st.markdown(f"**Species Count:** {len(classifier.species_list)} classes")

        if model_meta.get("timestamp"):
            st.markdown(f"**Trained On:** `{model_meta['timestamp']}`")
        if model_mtime > 0:
            mtime_str = datetime.datetime.fromtimestamp(model_mtime).strftime("%Y-%m-%d %H:%M:%S")
            st.markdown(f"**Last Exported:** `{mtime_str}`")
        if model_meta.get("best_val_acc"):
            st.markdown(f"**Validation Accuracy:** `{model_meta['best_val_acc'] * 100:.1f}%`")

        if st.button("🔄 Reload Model from Disk"):
            st.cache_resource.clear()
            st.rerun()

        st.divider()
        st.markdown("**Runtime Engine:** ONNX Runtime (`int8`)")
        st.markdown(f"**Model Size:** {model_size_mb:.1f} MB")

        st.divider()
        st.subheader("Confidence Thresholds")
        high_thresh = st.slider("High Confidence Threshold (%)", min_value=50, max_value=95, value=80, step=5) / 100.0
        mod_thresh = st.slider("Moderate Threshold (%)", min_value=30, max_value=75, value=60, step=5) / 100.0

        st.divider()
        st.caption("Submit multiple photos of the same specimen (dorsal, ventral, head, fins, tail) for highest accuracy.")

    # Main responsive layout (2 columns on desktop; auto-stacks on mobile)
    col_input, col_results = st.columns([1, 1], gap="large")

    images_pil: List[Image.Image] = []
    with col_input:
        st.markdown('<h3 class="desktop-upload-header">📁 Upload Specimen Photo(s)</h3>', unsafe_allow_html=True)
        tab_upload, tab_camera = st.tabs(["📁 Upload / Gallery", "📷 Quick Camera"])

        with tab_upload:
            uploaded_files = st.file_uploader(
                "Select 1 or more photos of the specimen:",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=True,
            )
            if uploaded_files:
                for f in uploaded_files:
                    images_pil.append(open_mobile_safe_image(f.getvalue()))

        with tab_camera:
            cam_photo = st.camera_input("Take a photo of the specimen")
            if cam_photo and not images_pil:
                images_pil.append(open_mobile_safe_image(cam_photo.getvalue()))

        if images_pil:
            with st.expander(f"Preview {len(images_pil)} selected photo(s)", expanded=(len(images_pil) <= 2)):
                thumb_cols = st.columns(min(len(images_pil), 2))
                for idx, img in enumerate(images_pil):
                    with thumb_cols[idx % 2]:
                        st.image(img, caption=f"Photo #{idx + 1}", use_container_width=True)
        else:
            st.info("👆 Upload specimen photo(s) above to begin identification.")

    with col_results:
        st.subheader("📊 Identification Results")
        if images_pil:
            with st.spinner("Analyzing anatomical features..."):
                result = classifier.predict(
                    images_pil,
                    top_k=3,
                    high_conf_thresh=high_thresh,
                    mod_conf_thresh=mod_thresh,
                )

            top_sp = result["top_species"]
            top_conf = result["top_confidence"]
            tier = result["confidence_tier"]

            tier_class = {
                "High Confidence": "tier-high",
                "Moderate Confidence": "tier-mod",
                "Uncertain": "tier-low",
            }.get(tier, "tier-mod")

            st.markdown(f"""
            <div class="pred-card">
                <span class="tier-badge {tier_class}">{tier.upper()}</span>
                <div class="pred-title">{top_sp}</div>
                <div style="font-size: 1.05rem; color: #4a5568;">
                    Confidence: <strong>{top_conf * 100:.1f}%</strong> (pooled across {result['num_photos_analyzed']} photo(s))
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("#### Top Predicted Candidates")
            for rank, cand in enumerate(result["top_k"], 1):
                st.progress(
                    min(max(cand["confidence"], 0.0), 1.0),
                    text=f"**{rank}. _{cand['species']}_** — {cand['confidence_pct']}",
                )

            if tier != "High Confidence":
                st.warning(
                    "📸 **Tip:** Confidence is below the high threshold. "
                    "Try adding another angle (full dorsal view, head/snout, dorsal fins, or tail base) to improve accuracy."
                )
        else:
            st.markdown(
                """
                <div style="text-align: center; padding: 2.5rem 1rem; color: #a0aec0; border: 2px dashed #e2e8f0; border-radius: 8px;">
                    Awaiting photo upload...
                </div>
                """,
                unsafe_allow_html=True,
            )


if __name__ == "__main__":
    main()
