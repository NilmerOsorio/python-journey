# Render web service image for Superhero Catcher.
# Python 3.13 matches .python-version and the pinned MediaPipe 1.2.2 wheel.
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=10000

# MediaPipe needs GLES/EGL at runtime. Render's native Python image does not
# provide libGLESv2.so.2, so those system libraries are installed here.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libegl1 \
        libgles2 \
        libgl1 \
        libglib2.0-0 \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./

# MediaPipe also requests the GUI OpenCV wheel. Keep only the pinned headless provider.
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y opencv-contrib-python \
    && pip install --no-cache-dir --force-reinstall --no-deps opencv-contrib-python-headless==5.0.0.93

COPY . .

# Fetch both models during the image build so runtime has no download step.
RUN python setup_models.py

EXPOSE 10000

CMD ["python", "app.py"]
