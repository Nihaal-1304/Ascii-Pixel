
import streamlit as st
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import tempfile
import os
import io

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Ascii-Pixel | Video Converter",
    page_icon="🎨",
    layout="wide"
)

ASCII_CHARS = " .:-=+*#%@"

# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background-color: #080B14;
    color: white;
}
h1 {
    color: #00E5FF;
    text-align: center;
}
.subtitle {
    text-align: center;
    color: #AAB4CC;
    font-size: 18px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("# 🎨 ASCII-PIXEL")
st.markdown(
    '<p class="subtitle">Turning pixels into colourful characters.</p>',
    unsafe_allow_html=True
)

st.divider()

# ---------------- VIDEO INPUT ----------------

st.subheader("🎬 Select your video")

uploaded_file = st.file_uploader(
    "Upload an MP4 video",
    type=["mp4", "avi", "mov", "mkv"]
)

default_video = "eye.mp4"

if uploaded_file:
    video_bytes = uploaded_file.read()
    video_source = io.BytesIO(video_bytes)
else:
    if not os.path.exists(default_video):
        st.error("Default video eye.mp4 not found.")
        st.stop()

    video_source = default_video

# ---------------- SETTINGS ----------------

col1, col2 = st.columns(2)

with col1:
    mode = st.selectbox(
        "ASCII Mode",
        ["Colour ASCII", "Black & White ASCII"]
    )

with col2:
    cols = st.slider(
        "ASCII Resolution",
        min_value=40,
        max_value=160,
        value=110
    )

fps = st.slider(
    "Animation Speed (FPS)",
    min_value=5,
    max_value=20,
    value=12
)

st.divider()

# ---------------- ASCII CONVERSION ----------------

def convert_video(source, columns, mode, target_fps):

    temp_path = None

    if isinstance(source, io.BytesIO):
        with tempfile.NamedTemporaryFile(
            suffix=".mp4", delete=False
        ) as temp:
            temp.write(source.getvalue())
            temp_path = temp.name
        path = temp_path
    else:
        path = source

    cap = cv2.VideoCapture(path)

    if not cap.isOpened():
        if temp_path:
            os.remove(temp_path)
        raise ValueError("Cannot open video.")

    original_fps = cap.get(cv2.CAP_PROP_FPS)

    if original_fps <= 0:
        original_fps = 30

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames <= 0:
        cap.release()
        if temp_path:
            os.remove(temp_path)
        raise ValueError("Video contains no readable frames.")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    font_size = 10

    try:
        font = ImageFont.truetype(
            "DejaVuSansMono.ttf", font_size
        )
    except OSError:
        font = ImageFont.load_default()

    bbox = font.getbbox("A")
    cell_w = max(1, bbox[2] - bbox[0])
    cell_h = max(1, bbox[3] - bbox[1])

    rows = max(
        1,
        int(columns * height / width * cell_w / cell_h)
    )

    duration = 1000 // target_fps
    frame_step = max(1, round(original_fps / target_fps))

    frames = []

    progress = st.progress(0)
    status = st.empty()

    frame_index = 0
    processed = 0
    max_frames = 180

    while processed < max_frames:

        ret, frame = cap.read()

        if not ret:
            break

        if frame_index % frame_step == 0:

            small = cv2.resize(
                frame,
                (columns, rows),
                interpolation=cv2.INTER_AREA
            )

            gray = cv2.cvtColor(
                small,
                cv2.COLOR_BGR2GRAY
            )

            if mode == "Black & White ASCII":
                gray = cv2.normalize(
                    gray, None, 0, 255,
                    cv2.NORM_MINMAX
                )

            rgb = cv2.cvtColor(
                small, cv2.COLOR_BGR2RGB
            )

            image = Image.new(
                "RGB",
                (columns * cell_w, rows * cell_h),
                (0, 0, 0)
            )

            draw = ImageDraw.Draw(image)

            for y in range(rows):
                for x in range(columns):

                    brightness = int(gray[y, x])

                    char_index = int(
                        brightness / 255 *
                        (len(ASCII_CHARS) - 1)
                    )

                    char = ASCII_CHARS[char_index]

                    if char == " ":
                        continue

                    if mode == "Colour ASCII":
                        color = tuple(
                            int(v) for v in rgb[y, x]
                        )
                    else:
                        color = (255, 255, 255)

                    draw.text(
                        (x * cell_w, y * cell_h),
                        char,
                        font=font,
                        fill=color
                    )

            frames.append(image)
            processed += 1

            progress.progress(
                min(processed / max_frames, 1.0)
            )

            status.write(
                f"Processing frame {processed}..."
            )

        frame_index += 1

    cap.release()

    if temp_path and os.path.exists(temp_path):
        os.remove(temp_path)

    progress.empty()
    status.empty()

    if not frames:
        raise ValueError("No frames could be processed.")

    output = io.BytesIO()

    frames[0].save(
        output,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=duration,
        loop=0,
        optimize=False
    )

    output.seek(0)

    return output

# ---------------- GENERATE ANIMATION ----------------

if st.button("✨ Generate ASCII Animation", type="primary"):

    try:
        with st.spinner("Converting video into ASCII art..."):

            animation = convert_video(
                video_source,
                cols,
                mode,
                fps
            )

        st.success("ASCII animation generated successfully!")

        st.subheader("Your ASCII Animation")

        st.image(animation, use_container_width=True)

        st.download_button(
            "⬇️ Download ASCII Animation",
            data=animation.getvalue(),
            file_name="ascii_pixel.gif",
            mime="image/gif"
        )

    except Exception as error:
        st.error(f"Conversion failed: {error}")

# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    "<center>Made with ❤️ and Python | ASCII-PIXEL</center>",
    unsafe_allow_html=True
)
