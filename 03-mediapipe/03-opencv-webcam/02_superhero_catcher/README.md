# 🎮 Superhero Catcher

Superhero Catcher is a one-player browser game that uses an ordinary webcam as the controller. Move one hand, or your head, from side to side to guide a yellow net under falling masked heroes. The game is served by a small Python web server, while the pictures and sounds are drawn in the browser.

The aim is to show how a responsive game can be built without special hardware, a downloaded app or an account. The player only needs a modern browser, a webcam and permission to use the camera. The tracking work happens on the server, so the browser stays relatively simple.

## ▶️ Play the game

[Open Superhero Catcher on Render](https://python-journey-r080.onrender.com)

The free host sleeps after about 15 minutes without visitors. The next visit wakes it, which can take around a minute, so the first load may be slow or briefly show a timeout or a `502`/`503` error. Wait and refresh; the address does not change. While someone is playing, the live camera connection keeps the service awake.

If it still does not load after about a minute, check that the Render service says **Live** and that `/healthz` answers `{"status":"ok"}`. Free workspaces also have monthly hour and bandwidth limits; if those are exceeded, the service pauses until the next month.

## 🎯 What the player experiences

![The Superhero Catcher game screen, with falling heroes above the yellow net and the scoreboard at the top](docs/game-screen.png)

*The main game screen: scoreboard, play area and catching net.*

The game opens as a single panel with a city skyline, a scoreboard, four buttons and a collapsible settings area. The camera preview is mirrored, like a mirror, so moving right on screen moves the net right.

### How to play

1. Select **New Game** and allow camera access.
2. Keep one hand in view, or choose **Head control** in **Camera settings & results** and look towards the camera.
3. Hold still for a moment. The game learns your comfortable centre position and then begins.
4. Move left or right to catch heroes before they pass the bottom of the play area.
5. Use **Stop Camera** to pause and release the camera, then **Resume** to continue.
6. Use **End Game** to finish early, or **New Game** to record the current game and start another.

### Scoring and progression

| Rule | What happens |
|---|---|
| Catch | 10 points |
| Level | Rises every 10 catches; heroes fall 50% faster at each new level |
| Lives | Start with 3; lose 1 when a hero is missed; game over when none remain |
| Streak | 20 catches in a row earn 1 extra life; the streak then restarts |
| Extra lives | A clean run gives 4 lives after 20 catches and 5 after 40 |
| Control change | Keeps the current heroes, score and lives, then asks for fresh calibration |
| Brief tracking loss | In hand mode the net holds its last position for up to 0.35 seconds; in head mode play freezes immediately |

A short sound marks each catch and a different sound marks game over. If a sound cannot play, the game continues normally.

### Other features

- A live scoreboard shows score, level, streak and remaining lives.
- The settings panel contains the control selector, a results summary, a camera preview and a JSON download link.
- Up to two browser tabs can be connected at once; each tab has its own game and results. A third tab is refused until one closes.
- If the server disconnects, the page asks for a refresh. An unfinished game cannot be recovered.
- Anyone with the public link can play. There is no login.

## 🔒 Results and privacy

Camera frames travel from the browser to the server through a live two-way connection called a **WebSocket**. When the page uses HTTPS, that connection is encrypted as WSS. Frames are decoded in memory for tracking and are not saved as images or video. They also avoid Gradio's normal image upload and output caches.

Only numerical game records are stored. A browser download produces `superhero-results.json`. On Windows, local games are also written to `%LOCALAPPDATA%\Superhero Catcher\results\session-<unique-id>.json`. On the public server, each tab gets a temporary results file that is removed when the tab disconnects, so download the JSON before closing the page. If saving fails, the results remain available for download while the tab is open.

![The Camera settings & results panel showing the control selector, results summary, mirrored camera preview and download link](docs/camera-settings.png)

*The camera settings and results panel.*

| Result group | Columns | Meaning |
|---|---|---|
| Game identity | `game`, `start_mode`, `end_mode`, `mode_changes`, `end_reason` | Game number, control method at the start and end (1 = hand, 2 = head), number of method changes, and why it ended (1 = game over, 2 = manual end, 3 = restart) |
| Outcome | `score`, `level`, `catches`, `misses`, `remaining_lives`, `catch_rate` | Final score, level and counters; `catch_rate` is catches divided by catches plus misses |
| Timing and tracking | `active_seconds`, `final_speed`, `tracking_losses` | Active play time, the final speed multiplier, and the number of tracking freezes |

The browser and hosting platform may still keep ordinary request metadata in their logs, but this application does not log frame contents.

## 🗺️ Project map

| Area | File or folder | What it is responsible for |
|---|---|---|
| Web server | `app.py` | Starts the server, serves the game page and audio, exposes the health check, and connects the browser to the game transport. Also contains the older optional `--share` mode. |
| Shared settings | `config.py` | Holds the game rules, play-area size, speeds, tracking thresholds and the folder used for local results. Changing a value here changes the game's behaviour everywhere. |
| Page structure and style | `ui/game.html`, `ui/game.css` | Define the scoreboard, canvas, buttons, status text, privacy note, settings panel and camera preview, including the responsive layout. |
| Camera and controls | `ui/camera.js` | Opens the webcam, captures small JPEG frames, sends them over the WebSocket, updates the page from server replies, and starts the JSON download. |
| Drawing | `ui/rendering.js` | Draws the skyline, the three masked hero costumes and the net from the numbers sent by the server. |
| Sound | `ui/audio.js`, `assets/audio/` | Loads the two WAV clips and plays them once per scoring update, so repeated replies do not repeat sounds. |
| Live connection | `transport.py` | Accepts the WebSocket, checks that the request comes from the expected site, gives each tab its own session and detector, processes messages in order, and releases resources when the tab closes. |
| Movement tracking | `tracking.py` | Decodes each JPEG in memory and uses MediaPipe (Google's hand and face finding library) to report one horizontal position. Hand mode needs exactly one clear hand; head mode needs exactly one clear face. |
| Calibration and smoothing | `controller.py` | Learns the player's neutral position from five observations, smooths small jitters and expands the reachable range only after sustained movement. |
| Game state | `session.py` | Coordinates calibration, playing, pause, tracking loss, control changes, and the start/end of each game. It passes the net position to the game engine. |
| Game engine | `game.py` | A camera-independent simulation: heroes fall, the net moves, catches and misses are resolved, and score, level, lives and streak are updated. |
| Results | `metrics.py` | Builds one numerical row per finished game, writes the local JSON file and supplies the records for download. |
| Model setup | `setup_models.py`, `models/` | Downloads two public MediaPipe models into `models/` when needed. The folder is ignored by Git because the files are generated, not source code. |
| Public access rules | `deployment.py` | Reads the public HTTPS address and connection limit from the environment, rejects unexpected origins, and blocks Gradio file routes that the game does not need. |
| Temporary sharing | `sharing.py` | Legacy helper that can create a temporary HTTPS link with `python app.py --share`. It uses pinned internal Gradio APIs and is not the submitted public link. |
| Dependencies | `requirements.txt`, `.python-version` | Pin Gradio 6.32.0, MediaPipe 1.2.2, only one OpenCV provider per platform, and Python 3.13. |
| Container build | `Dockerfile`, `.dockerignore` | Build the Render image with the system libraries MediaPipe needs, install the dependencies, download the models and start the server. |
| Tests | `tests/` | Unit tests for the game rules, sessions, WebSocket behaviour and public-origin checks. |
| Documentation | `README.md`, `DEPLOYMENT.md` | This overview and the detailed Render deployment guide. |
| Local notes | `PROJECT_PLAN.md` | An ignored local planning record. It is not part of the submitted source. |
| Version-control rules | `.gitignore` | Keeps virtual environments, caches, downloaded models, results and old executable-packaging artefacts out of Git. |

## 🔗 How the parts work together

### The journey of one camera frame

1. The browser loads the page from `app.py`. `ui/game.html`, `ui/game.css`, `ui/rendering.js`, `ui/audio.js` and `ui/camera.js` are supplied through a Gradio custom HTML component mounted in the FastAPI server.
2. `ui/camera.js` opens a WebSocket to `/play`. This is a persistent, two-way link, so frames and game state can be exchanged without reloading the page.
3. When the player starts or resumes, the browser requests camera permission and shows a mirrored preview. About every 80 milliseconds it captures a small JPEG, at most 640 pixels on the longest side, and sends it to the server. It waits for the reply before capturing again, so a slow detector cannot build up a queue of old frames.
4. `transport.py` checks the origin and the two-tab limit, then passes the frame to that tab's own `Session` and `Tracker`.
5. `tracking.py` decodes the JPEG in memory. MediaPipe finds one hand or one face and returns a horizontal position, or `None` when the input is unclear.
6. `controller.py` turns that raw position into a smooth value between 0 and 1. `session.py` uses it for calibration, pause and tracking recovery, then calls `game.py` with the elapsed active time.
7. `game.py` moves the heroes and net, resolves crossings, and updates score, level, lives and streak. It does not know anything about cameras, which makes the rules easy to test on their own.
8. The server sends back only numbers and short status text. The browser redraws the canvas, enables the correct buttons, plays any sound and updates the scoreboard. `metrics.py` records a result row when the game finishes.

### Why this split is useful

- The browser owns the camera, the visuals and the sounds, so no video is uploaded as a file.
- Python owns the rules and the tracking, so every tab gets an isolated game even though one server process handles them all.
- MediaPipe works on frames in memory; only numerical results reach disk.
- The game engine is independent of the camera, so the rules can be tested without a webcam.

## Configuration at a glance

Most gameplay values are in `config.py`:

| Value | Current setting | Meaning |
|---|---|---|
| Starting lives | 3 | Lives before the first catch |
| Points per catch | 10 | Score gained per hero |
| Level length | 10 catches | Each level multiplies falling speed by 1.5 |
| Extra-life streak | 20 catches | One extra life per completed streak |
| Hero spawn interval | 1.25 active seconds | Time between new heroes |
| Play area | 800 × 460 relative pixels | Size used by the simulation and canvas |
| Camera capture limit | 640 pixels | Longest side of each sent frame |
| Hand grace period | 0.35 seconds | How long a brief hand loss holds the net |
| Frame gap limit | 0.65 seconds | Longer gaps discard unsampled time |
| Connected tabs | 2 | Default limit; override with `MAX_CONNECTIONS` |

Public servers also read `RENDER_EXTERNAL_URL` or `PUBLIC_ORIGIN` to learn the single HTTPS address they are allowed to trust. These values are set by the host, not by the player.

## Running the project locally

Open `02_superhero_catcher` in Visual Studio Code. The project targets 64-bit Python 3.13. In a PowerShell terminal, run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_models.py
.\.venv\Scripts\python.exe app.py
```

Skip the first command if the folder already has a `.venv`. Installation needs access to PyPI and Google's model storage. Then open <http://127.0.0.1:7860>, allow camera access and press **Ctrl+C** in the terminal to stop the server. Without a public host address, the server listens only on the local machine.

## 🌐 Running the project publicly

The submitted public link is a Free Render web service built from `Dockerfile`. Render's normal Python image does not include `libGLESv2.so.2`, which MediaPipe needs when a detector starts, so the Docker image installs the missing system libraries, downloads both models during the build and starts `python app.py` on the port provided by Render.

In Render, use the Docker runtime with **Root Directory** set to `03-mediapipe/03-opencv-webcam/02_superhero_catcher`, **Dockerfile Path** set to `Dockerfile` and **Docker Context** set to `.`. Leave Build Command and Start Command unset, and set **Health Check Path** to `/healthz`. Render supplies `PORT` and `RENDER_EXTERNAL_URL`. Keep the account without a payment method so that overages suspend the service instead of charging.

The Free plan sleeps after about 15 minutes without traffic and can take around a minute to wake; the address stays the same. See [DEPLOYMENT.md](DEPLOYMENT.md) for the full dashboard steps, privacy notes, limits and checks.

`python app.py --share` remains available for short-lived tests from a running PC or Colab session, but it depends on Gradio's sharing service, whose certificate expired on 28 November 2026. It is not the link to submit.

## ✅ Checking that everything works

Run the automated suite from the project folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

The tests cover game rules, elapsed time at different update rates, catches and simultaneous misses, repeated streak rewards, extra lives, automatic centring, adaptive reach, stale samples, tracking recovery, pause and restart, control changes, tab isolation, result exports, failed saves and socket cleanup. Camera inputs are generated colours and known landmarks, so no physical webcam is required.

A live check with a real camera is still needed. Play once with each control, move to both edges, leave the frame briefly and for longer, change control method during play, open two tabs, finish a game and compare the scoreboard with the downloaded JSON. Ask permission before involving another person, and make sure a child has an adult present.

## Further reading

- [Deployment guide](DEPLOYMENT.md)
- [Gradio custom HTML components](https://gradio.app/guides/custom-HTML-components)
- [Mounting Gradio in a FastAPI application](https://gradio.app/docs/gradio/mount_gradio_app)
- [MediaPipe Hand Landmarker for Python](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python)
- [MediaPipe Face Detector for Python](https://ai.google.dev/edge/mediapipe/solutions/vision/face_detector/python)
- [pandas DataFrame JSON export](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_json.html)
