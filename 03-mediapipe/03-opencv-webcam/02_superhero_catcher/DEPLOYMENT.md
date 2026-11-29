# Public deployment: Render Free (Docker)

The submitted game is served by a Free Render web service built from the `Dockerfile` in this
activity. The FastAPI app serves Gradio at `/`, audio at `/assets/audio/` and the browser's
binary camera transport at `/play`. Render's HTTPS proxy upgrades the browser connection to
WSS on the same public port. No paid hardware or persistent storage is required. Keep **no
payment method** on the Render account so that overages suspend service and builds instead of
incurring charges.

## Why Docker is required

MediaPipe 1.2.2 needs `libGLESv2.so.2` when a Hand Landmarker or Face Detector is created.
Render's native Python image does not provide that shared library, which produces
`Tracker unavailable. libGLESv2.so.2: cannot open shared object file` when a player selects
**New Game**. Operating-system packages cannot be installed in Render's native runtime, so
the service uses the Docker runtime. The Dockerfile:

- installs `libegl1`, `libgles2`, `libgl1`, `libglib2.0-0` and `libgomp1`;
- installs the pinned Python dependencies from `requirements.txt`;
- removes the GUI OpenCV wheel requested by MediaPipe and reinstalls
  `opencv-contrib-python-headless==5.0.0.93`, leaving only one `cv2` provider;
- downloads both models with `setup_models.py` during the image build;
- runs `python app.py` on the port supplied by Render.

## Before creating the service

1. Publish only this activity in the existing GitHub repository. The tracked source,
   `Dockerfile`, `.dockerignore`, `ui/` and `assets/audio/` must be included. Keep
   `PROJECT_PLAN.md`, `.venv/`, `models/`, `results/`, private environment files and any
   Windows packaging leftovers excluded. No camera imagery belongs in the repository.
2. Sign in to [Render](https://dashboard.render.com/) and connect the GitHub repository.
   Do not add a payment method. Choose **New > Web Service**, **Free** instance, and the
   intended branch.
3. Set **Root Directory** to
   `03-mediapipe/03-opencv-webcam/02_superhero_catcher` (forward slashes).
4. Set **Runtime** to **Docker**, **Dockerfile Path** to `Dockerfile`, and **Docker Context**
   to `.`. Leave **Build Command** and **Start Command** unset; the Dockerfile supplies both.
5. Set **Health Check Path** to `/healthz`. Render supplies `PORT` and
   `RENDER_EXTERNAL_URL`. The app binds to `0.0.0.0` when a public origin is present and
   trusts only that HTTPS origin. Leave `PUBLIC_ORIGIN` unset for the default `onrender.com`
   address. Leave the worker count at one. Select manual deploys if you want to decide when
   pushes restart active games.
6. Optionally set `MAX_CONNECTIONS=1` if the Free instance shows memory pressure or latency.
   The default allows two connected game tabs.
7. Confirm the plan says **Free** before creating the service. Wait for **Live** and open the
   HTTPS address shown by Render; do not guess the URL.

## Public acceptance check

Check `/healthz`, the page, audio playback, browser camera permission and the WebSocket at
`wss://YOUR-SERVICE.onrender.com/play` in browser developer tools. Play with hand, then head;
check both directions, lost tracking and recovery, Stop Camera, Resume, New Game and End Game.
Check ten catches raise the level, twenty consecutive catches add a life, misses reset the
streak, and the final miss plays the game-over sound. Open two separate tabs and verify that
their scores and JSON downloads do not cross. Finish a game, download the JSON, close the tab,
and check that the disconnected session can no longer retrieve its results. Check from a
second device if available. A physical webcam is necessary for tracking and calibration
verification; Python tests alone do not establish it.

## Storage, privacy and practical limits

Camera JPEG frames travel over HTTPS/WSS from the player's browser to the Render server for
in-memory MediaPipe inference. They do not enter Gradio's image upload/output pipeline, and
this app does not save images or video. The local preview and drawing are rendered in the
browser. Numerical pandas records are saved as a private per-connection JSON file, exposed
through that same socket only; the file and in-memory results vanish when the tab disconnects,
the instance restarts, redeploys or sleeps. Download JSON **before closing the tab**. There
are no accounts or durable results. Host and browser infrastructure can retain routine
network metadata; this code does not log frame contents.

The Free instance has 512 MB RAM and 0.1 CPU. At most two browser sockets connect
simultaneously (set `MAX_CONNECTIONS=1` if memory or latency requires it); inference could be
too slow or exhaust memory. A slow reply backpressures the browser's frame sender and a long
gap freezes movement. An idle detector closes after ten seconds without messages. If the
server restarts, reconnect by refreshing; unfinished games are lost. The actual public build
and physical play-through must confirm that the plan is viable.

Render sleeps the instance after 15 minutes without inbound HTTP or WebSocket messages and
waking can take about a minute. The URL stays the same. Free workspaces have 750 instance
hours per calendar month; exhausting them suspends free services until the next month. A
Hobby workspace includes 5 GB of outbound bandwidth monthly, and build minutes are limited
too. **Without a payment method**, exceeding outbound bandwidth suspends services for the
month and exceeding build minutes disables new builds; with a payment method, overages may
incur charges. The filesystem is ephemeral. Render can restart an instance.

## Updating, restarting and stopping

After changing this activity, run
`./.venv/Scripts/python.exe -m unittest discover -s tests -v` on Windows, review the exact
staged paths, commit and push the chosen branch. A push triggers a new Docker image build if
automatic deploy is on; otherwise select **Manual Deploy > Deploy latest commit** in the
Render dashboard. A deployment interrupts ongoing sessions. Use the dashboard's **Restart
service** for a restart without changing source. To stop public access, suspend or delete the
Render web service from its Settings page (and remove any other service pointing at the
repository). A public GitHub repository remains public independently.

## Why the alternatives were not selected

Hugging Face now requires a paid subscription to create a normal Gradio CPU Space. Some
verified free accounts older than 30 days can host up to two ZeroGPU Spaces, but that GPU
system allocates time-limited GPU calls with visitor quotas. This CPU-based continuous
WebSocket tracking is not a GPU-decorated Gradio inference function and needs a substantial
redesign. A normal `share=True` launches a tunnel for the Gradio app, not a verified tunnel
for this separate FastAPI `/play` route. Gradio share links are temporary and its share
certificate expired on 28 November 2026, so the local `--share` route is not suitable for a
submission that must remain available days later. Neither alternative has been validated for
the complete game.
