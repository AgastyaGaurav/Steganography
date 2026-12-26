"""Run locally: python -m streamlit run app.py"""
import hashlib
from pathlib import Path

import streamlit as st

from stegano import (
    MODES, SteganographyError, capacity_bytes, decode_image, encode_image,
    inspect_image, load_image, save_png,
)

st.set_page_config(page_title="PixelVault | Steganography", page_icon="🔐", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1250px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid #334155;}
[data-testid="stMetricValue"] {font-size: 1.55rem;}
h1 {letter-spacing: -0.04em;}
</style>
""", unsafe_allow_html=True)


def human_bytes(size: int) -> str:
    if size < 1024:
        return f"{size:,} B"
    if size < 1024**2:
        return f"{size/1024:.1f} KB"
    return f"{size/1024**2:.2f} MB"


def fingerprint(*values: bytes) -> str:
    digest = hashlib.sha256()
    for value in values:
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return digest.hexdigest()


def invalidate(view: str) -> None:
    st.session_state.pop(f"{view}_result", None)


def clear_view(view: str) -> None:
    invalidate(view)
    st.session_state[f"{view}_generation"] = st.session_state.get(f"{view}_generation", 0) + 1


with st.sidebar:
    st.title("PixelVault")
    st.caption("PYTHON STEGANOGRAPHY LAB")
    page = st.radio("Workspace", ["Encode text", "Decode image", "How it works"],
                    label_visibility="collapsed")
    st.divider()
    st.markdown("**Local Python processing**")
    st.caption("The dashboard sends files to the Streamlit server. Run it on your own machine to keep files local.")


if page == "Encode text":
    title, action = st.columns([5, 1], vertical_alignment="center")
    with title:
        st.title("Hide text in an image")
        st.caption("Choose a carrier, supply a message, and export a lossless PNG.")
    with action:
        st.button("Reset", key="reset_enc", on_click=clear_view, args=("encode",))
    generation = st.session_state.get("encode_generation", 0)
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("1. Carrier image")
            carrier = st.file_uploader(
                "Select or drop a PNG, JPEG or WebP", type=["png", "jpg", "jpeg", "webp"],
                key=f"carrier-{generation}", on_change=invalidate, args=("encode",)
            )
            image = None
            raw = b""
            if carrier is not None:
                raw = carrier.getvalue()
                try:
                    image = load_image(raw)
                    st.image(image, caption=f"{carrier.name} · {image.width} × {image.height} px",
                             width=min(420, image.width))
                except SteganographyError as exc:
                    st.error(str(exc))
        with st.container(border=True):
            st.subheader("2. Secret message")
            source = st.radio("Message source", ["Type text", "Upload text file"],
                              horizontal=True, key=f"source-{generation}",
                              on_change=invalidate, args=("encode",))
            message = ""
            if source == "Type text":
                message = st.text_area("Text to hide", height=150, placeholder="Enter your message…",
                                       key=f"text-{generation}", on_change=invalidate, args=("encode",))
            else:
                document = st.file_uploader("UTF-8 text file (.txt)", type=["txt"],
                                            key=f"txt-{generation}", on_change=invalidate, args=("encode",))
                if document:
                    try:
                        if document.size > 10 * 1024**2:
                            raise ValueError("Text file exceeds 10 MB.")
                        message = document.getvalue().decode("utf-8")
                        st.text_area("Text file preview", message, height=150, disabled=True)
                    except (UnicodeDecodeError, ValueError) as exc:
                        st.error(f"Unable to read UTF-8 text: {exc}")
            size = len(message.encode("utf-8"))
            st.caption(f"Message size: {human_bytes(size)}")
        with st.container(border=True):
            st.subheader("3. Hiding method")
            mode = st.radio(
                "Select a method", list(MODES),
                format_func=lambda n: f"{MODES[n].level} · {MODES[n].name}",
                key=f"mode-{generation}", on_change=invalidate, args=("encode",),
                help="Basic: 1 bit/channel. Intermediate: 2 bits/channel. Advanced: AES-256-GCM + 1 bit/channel."
            )
            password = ""
            if MODES[mode].encrypted:
                password = st.text_input("Encryption passphrase", type="password",
                                         key=f"enc-pass-{generation}",
                                         on_change=invalidate, args=("encode",),
                                         help="At least 12 characters. The original passphrase is required to decode.")
                if password and len(password) < 12:
                    st.warning("Use a passphrase of at least 12 characters.")
    with right:
        with st.container(border=True):
            st.subheader("Capacity")
            cap = capacity_bytes(image, mode) if image is not None else 0
            a, b = st.columns(2)
            a.metric("Message", human_bytes(size))
            b.metric("Available", human_bytes(cap) if image is not None else "—")
            st.progress(min(1.0, size/cap) if cap else (1.0 if size else 0.0))
            st.caption(f"Method: {MODES[mode].name} · Output: PNG")
            if image is not None and size > cap:
                st.error("The message is too large for this image and method.")
            elif image is not None and size:
                st.success("Message fits within selected image.")
        with st.container(border=True):
            st.subheader("Output image")
            valid = (image is not None and 0 < size <= cap
                     and (not MODES[mode].encrypted or len(password) >= 12))
            signature = fingerprint(raw, message.encode("utf-8"), str(mode).encode(), password.encode("utf-8"))
            if st.button("Encode image", type="primary", disabled=not valid, use_container_width=True):
                invalidate("encode")
                try:
                    with st.spinner("Embedding text and creating PNG…"):
                        encoded = encode_image(image, message, mode, password)
                        result = save_png(encoded)
                    st.session_state["encode_result"] = (signature, result, Path(carrier.name).stem + "-pixelvault.png")
                except SteganographyError as exc:
                    st.error(str(exc))
            saved = st.session_state.get("encode_result")
            if saved and saved[0] == signature:
                st.success("Message embedded successfully.")
                st.image(saved[1], caption="Encoded PNG preview", use_container_width=True)
                st.download_button("Download PNG", saved[1], file_name=saved[2], mime="image/png",
                                   use_container_width=True)
            else:
                st.info("Your encoded image will appear here.")
            st.caption("Keep the exported PNG unchanged. JPEG conversion, cropping, and resizing can destroy the payload.")

elif page == "Decode image":
    title, action = st.columns([5, 1], vertical_alignment="center")
    with title:
        st.title("Recover hidden text")
        st.caption("Load an original PixelVault PNG. The method is detected automatically.")
    with action:
        st.button("Reset", key="reset_dec", on_click=clear_view, args=("decode",))
    generation = st.session_state.get("decode_generation", 0)
    left, right = st.columns([1, 1], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("1. Encoded image")
            upload = st.file_uploader("Choose the encoded PNG", type=["png"],
                                      key=f"decode-{generation}", on_change=invalidate, args=("decode",))
            metadata, image, raw = None, None, b""
            if upload is not None:
                try:
                    raw = upload.getvalue()
                    image = load_image(raw, decode=True)
                    st.image(image, caption=f"{upload.name} · {image.width} × {image.height} px",
                             width=min(420, image.width))
                    metadata = inspect_image(image)
                except SteganographyError as exc:
                    st.warning(str(exc))
        with st.container(border=True):
            st.subheader("2. Detection")
            password = ""
            if metadata:
                st.success("PixelVault header detected.")
                st.markdown(f"**Method:** {metadata.method.name}")
                st.caption(f"Stored payload: {human_bytes(metadata.payload_bytes)}")
                if metadata.method.encrypted:
                    password = st.text_input("Original passphrase", type="password",
                                             key=f"dec-pass-{generation}", on_change=invalidate,
                                             args=("decode",))
            else:
                st.info("Upload a compatible PNG to detect the hiding method.")
            signature = fingerprint(raw, password.encode("utf-8"))
            valid = metadata is not None and (not metadata.method.encrypted or bool(password))
            if st.button("Decode image", type="primary", disabled=not valid, use_container_width=True):
                invalidate("decode")
                try:
                    with st.spinner("Extracting and checking message…"):
                        result = decode_image(image, password)
                    st.session_state["decode_result"] = (signature, result)
                except SteganographyError as exc:
                    st.error(str(exc))
    with right:
        with st.container(border=True):
            st.subheader("Recovered message")
            saved = st.session_state.get("decode_result")
            if saved and saved[0] == signature:
                st.success("Text recovered and integrity verified.")
                st.code(saved[1], language=None, wrap_lines=True)
                st.caption(f"Recovered text: {human_bytes(len(saved[1].encode('utf-8')))}")
                st.download_button("Download recovered text", saved[1].encode("utf-8"),
                                   file_name="pixelvault-recovered.txt", mime="text/plain",
                                   use_container_width=True)
            else:
                st.info("Decoded text will appear here.")

else:
    st.title("How it works")
    cols = st.columns(3, gap="medium")
    descriptions = [
        "Changes the lowest bit of each RGB channel. Values change by at most one. This method does not encrypt data.",
        "Changes the two lowest bits of each RGB channel. Increases capacity at the cost of greater pixel changes.",
        "Encrypts the message with AES-256-GCM before embedding it with basic LSB. PBKDF2 derives a key from the passphrase.",
    ]
    for index, col in enumerate(cols, start=1):
        with col, st.container(border=True):
            st.caption(MODES[index].level)
            st.subheader(MODES[index].name)
            st.write(descriptions[index - 1])
    st.subheader("Limitations")
    st.markdown("""
- Steganography is not guaranteed to be undetectable.
- Basic and high-capacity LSB have no encryption.
- Resizing, cropping, compression or filter changes can corrupt hidden data.
- The decoder supports PixelVault v1 images, not arbitrary third-party formats.
- Transparent carriers are composited onto white before encoding.
- This is an educational prototype, not an independently audited secure communication product.
""")
