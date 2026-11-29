# Superhero Catcher

Activity 8 is a browser webcam game for one player per browser tab. Move a hand or your head horizontally to guide the yellow net under the falling masked heroes. Each catch earns **10 points**. Start with **3 lives**, lose **1 life per miss**, and move up a level every **10 catches**. Every **20 heroes caught in a row** add one life to your current total, even when you still have all three starting lives. With no misses, 20 catches give you four lives and 40 give you five. The streak starts again after each reward or miss. Losing the last life ends the game.

## Windows desktop edition

Send players the single file `dist\SuperheroCatcher.exe`. Double-click it and leave the small
Superhero Catcher window open while playing. It opens the Gradio game in the default browser.
**Open game** reopens the local address. Each launch owns a separate available loopback port.
The first screen may take several seconds to appear while the executable extracts its runtime.
The two tracking models and the interface are included. A local browser with webcam support
and camera permission is required. No player setup, account or internet connection is required.

Select **New Game**, allow the camera and hold one hand in view while it centres. For head
control, choose **Camera settings & results → Control method → Head control**. After game
over or **End Game**, open the same panel and select **Download results as JSON**. The browser
uses its normal download location. Each tab has its own history. **Close game** in the small
launcher window stops that instance and disconnects its tabs. Closing only a browser tab
releases its camera and leaves the launcher running.

In File Explorer, enter `%LOCALAPPDATA%\Superhero Catcher\results` for saved numerical
results or `%LOCALAPPDATA%\Superhero Catcher\logs` for startup diagnostics.
The desktop edition ignores the source server's public-host and sharing options.

### Rebuild in VS Code

From a PowerShell terminal in this activity, use 64-bit Windows Python 3.13 (the build
snapshot uses 3.13.15). The script installs pinned dependencies, checks the models, runs
the unit tests, builds the windowed executable and inspects its archive.

```powershell
.\build_windows.ps1
```

The output is `dist\SuperheroCatcher.exe`. Installing build tools or fetching missing models
on the developer's PC requires internet access. For a build using a local wheel directory,
provide `-Wheelhouse C:\path\to\wheels` and place both verified models in `models` first.
The build reads the repository's MIT licence. Its combined third-party notices are in the
bundle at `third_party/NOTICES.txt` and in the build directory at
`build/SuperheroCatcher/notices/NOTICES.txt`.

### Verify a release

The browser acceptance test uses Node.js, Playwright and Microsoft Edge on the build PC.
From this folder, install the browser test library into an ignored directory and run the
checks. The test starts the executable with an isolated browser profile and per-user data
directory, tests numerical downloads for game over and manual end, then relaunches it.

```powershell
npm install --prefix .runtime/browser-test playwright
$env:NODE_PATH = (Resolve-Path .runtime/browser-test/node_modules).Path
.\.venv\Scripts\python.exe tests/windows_acceptance.py
```

The browser test uses a sample portrait. Physical camera permission, hand and head movement,
comfort and audible playback require a live check. Run **New Game** with each control on the
recipient's Windows version when extending platform coverage.

## Temporary public link from your PC

From this activity's VS Code terminal, run:

```powershell
.\.venv\Scripts\python.exe app.py --share
```

Copy the HTTPS address printed after `Public game URL`. Wait for `Application startup complete` before opening it. Share that address with players. They open it in a modern browser, select **New Game** and allow their own camera. They can use a different network and need no Python installation or account. On a phone, open the address in Chrome or Safari if a messaging application's embedded browser cannot use the camera.

Keep this PC awake, connected to the internet, and the Python process running. Press **Ctrl+C** in the terminal to close the server and its sharing tunnel. Closing the terminal, stopping Python, losing internet access or shutting down the PC makes the link unavailable. Restart with the same command and copy the new address. Gradio describes share links as free and temporary, lasting up to one week on a best-effort basis. Service availability can end a session earlier. See [Gradio's sharing guide](https://gradio.app/guides/sharing-your-app).

`app.py` reserves a loopback port and starts the existing FastAPI application. `sharing.py` uses Gradio's own FRP tunnel, the mechanism used by `launch(share=True)`, to expose that entire server, including `/play` and audio. The generated HTTPS origin is passed through the existing host and origin checks. The browser already selects WSS on HTTPS pages. This adapter uses internal Gradio APIs verified with the pinned **6.32.0**, so recheck it before upgrading Gradio. The first run downloads Gradio's tunnel executable and its certificate into the ignored `.runtime/sharing/` directory.

If the port is busy, close the other game server with Ctrl+C or choose a different port for this terminal:

```powershell
$env:PORT = '7861'
.\.venv\Scripts\python.exe app.py --share
```

If creating the link fails, check the displayed error, internet connection and whether your firewall or security software permits Python and Gradio's FRP executable. Gradio's API, download server and tunnel server must be reachable. A Windows `WinError 5` while starting the FRP helper means Windows denied execution. Check Windows Security's protection history or your organisation's application policy for `.runtime/sharing/frpc_windows_amd64_v0.3`, and retry from your own VS Code terminal where execution is permitted. The launcher closes any tunnel it started after a failed launch. No router port forwarding is needed. Running `app.py` without `--share` continues to use the existing local startup configuration.

For access-denied errors, open **Windows Security > Virus & threat protection > Protection history** and expand the entry at the time of the failed launch. Look for `frpc` or the activity directory and identify the detection or blocking reason. If no matching entry appears, check your other security software and application-control policy. The helper in this workspace matches the SHA-256 checksum shipped with Gradio 6.32.0, but its process creation is denied and the security event logs are inaccessible to the development session. The specific blocking component remains unconfirmed. See [Microsoft's Protection History instructions](https://support.microsoft.com/en-us/windows/security/windows-security/protection-history-in-the-windows-security-app).

Anyone with the link can play, and they can forward it. There is no login. Each visitor uses their own webcam, whose frames pass through Gradio's relay to MediaPipe on your PC. Frames are processed in memory. Only numerical results are written, in separate temporary directories removed when each public session disconnects. Players should download their JSON before closing the tab. Existing local result files and source files remain behind the application's blocked file routes.

The existing limit is **two connected game tabs**, including idle tabs. A third connection is refused until one closes. Your PC and internet connection handle the tracking work for all visitors. High latency or insufficient resources can reduce responsiveness and cause the existing tracking pauses. Physical cameras and gameplay from another network still require a live check. Sharing routes, exact origins, cleanup and session isolation are covered by automated checks.

## Existing Render deployment preparation

A public browser link is prepared for a **Free Render web service** using the existing FastAPI and Gradio application. Use this activity as the Render root, choose Python 3.13, build with `pip install -r requirements.txt && python setup_models.py`, and start with `python app.py`. Render supplies its HTTPS origin and port automatically; the browser uses WSS for `/play`. Keep the Render account without a payment method to avoid automatic overage charges. A working public URL and real-camera performance still require a live deployment and testing. See [the deployment guide](DEPLOYMENT.md) for the precise account steps, privacy behaviour, limits, checks, updates and removal.

## Run in VS Code on Windows

Open the `02_superhero_catcher` folder in VS Code. Open **Terminal → New Terminal** and run these PowerShell commands in that folder. This project targets 64-bit Windows and Python 3.13. Skip the first command if the activity already contains its own `.venv`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_models.py
.\.venv\Scripts\python.exe app.py
```

Installation needs access to PyPI and Google's model storage. The setup script fetches the versioned Hand Landmarker and short-range BlazeFace Face Detector into `models/`. Subsequent games use these local files. In VS Code, use **Python: Select Interpreter** to choose this folder's `.venv\Scripts\python.exe`. Running commands directly through that executable also works without activating PowerShell scripts.

Open [the local game](http://127.0.0.1:7860). Allow camera access when prompted. Use **Ctrl+C** in the terminal to stop the server. Without a public host environment, the server binds to loopback only.

## Play

1. Click **New Game** and allow camera access. Hand control is selected initially. To switch, open **Camera settings & results** and choose **Head control**.
2. Show one hand in a comfortable starting position or look towards the camera. The game centres the net and starts when it has seen you for five consecutive frames.
3. Move left or right to catch heroes. The preview acts as a mirror. Watch **Streak** on the scoreboard to see how close you are to an extra life. After every ten catches, the level rises and the heroes fall 50% faster than at the previous level. A rising chime marks each catch. Losing the last life plays a descending sound and stops the camera.
4. **Stop Camera** releases the camera and freezes the game. **Resume** reopens the camera and waits for a fresh position. With hand control, a brief dropout holds the net at its last position for up to 0.35 seconds of play. Catches and misses still count during the hold. A longer absence freezes the action until the hand returns.
5. Switching control methods preserves the heroes, lives and score. Show the new control, then press **Resume** when ready. **New Game** during play records the current game and centres the controls for the next player.
6. **End Game** records a partial game. The camera switches off. Open **Camera settings & results** for the summary or JSON download.

If the game reports a missing model, run `setup_models.py` and retry with **New Game** (or **Resume** for an active game). For a damaged model, remove the affected file from this activity's `models/` directory and rerun setup. For camera errors, check the permission next to the browser address, Windows camera permissions and whether another application has the device open. Enable the camera again. Refresh after a server disconnection to open a new session.

## How a camera movement becomes a catch

| File | Responsibility |
|---|---|
| `app.py`, `ui/game.html`, `ui/camera.js` | Host the Gradio component, request the browser camera and send one in-memory JPEG at a time. The browser waits for a reply before sampling again. |
| `transport.py` | Give each browser connection its own session and detector. Process its frames and commands in order. Release the detector when the socket closes or tracking stops. |
| `tracking.py` | Decode JPEG to RGB with OpenCV and NumPy. Run the selected MediaPipe task in VIDEO mode. Average the wrist and four knuckles for hand control, or read the nose tip for head control. Return one mirror-space horizontal value or a missing observation. |
| `controller.py` | Learn the starting position, smooth movement and adapt the left and right reach independently. |
| `session.py` | Manage calibration, pause, loss and recovery. Supply elapsed active seconds and a normalised position to the game. |
| `game.py`, `config.py` | Move heroes in logical pixels per second. At a crossing, interpolate the net's position and resolve the hero once. The engine can run without a camera. |
| `ui/rendering.js`, `ui/game.css` | Draw the dark blue play area, three original masked costumes and the net from numerical state. |
| `ui/audio.js`, `assets/audio/` | Play the two original WAV effects locally. Each scoring update has a sequence number so repeated replies remain silent. |
| `metrics.py` | Add one numerical row per recorded game, save the table and provide the same records for download. |

MediaPipe sees the original camera orientation. The adapter computes `1 − x` once for gameplay. A CSS mirror on the local preview gives a matching visual reference. The game places 0 and 1 at the outermost **net centre** positions so the whole net stays on screen.

### Why these four data structures fit

| Structure | How the game uses it |
|---|---|
| List of active heroes | The engine visits each falling hero each update. It keeps survivors in order and removes resolved heroes, so a caught hero cannot score twice. |
| Bounded `deque` of positions | Appending a new measurement drops the oldest when full. The short moving average reduces jitter. Clearing the deque on loss prevents an old position pulling the net back on recovery. |
| Stack of lives | A Python list starts with three life tokens. A completed streak pushes one additional token, and each miss calls `pop()`. Processing stops immediately when the final token is removed, even if several heroes reach the rim together. |
| pandas `DataFrame` | Each row describes one game with the same numerical columns. The table supports comparisons and supplies the JSON records. |

## Provisional tuning

The initial choices in `config.py` are for play-testing. Level 1 starts at 120 logical pixels per active second. Each new level multiplies the previous falling speed by 1.5. Levels 2, 3 and 4 run at 180, 270 and 405 pixels per active second. The catch that advances the level immediately changes the speed of every remaining hero, including for the rest of that update. A hero enters every 1.25 active seconds. The net is 128 pixels wide in an 800-pixel-wide arena. Collision uses the hero's 17-pixel radius. Misses resolve when the hero passes the rim.

The median of five consecutive valid positions sets the centre. Initial reach on each side is 18% of the camera width for a hand and 9% for a head, limited by the image boundary. This gives smaller head movements enough travel to reach the net's edges. During play, a side expands when all five recent positions extend beyond it. The centre stays anchored. The camera sends its full native aspect ratio at up to 640 pixels on its longest side. The browser requests uncropped capture where available. The physical field of view depends on the camera. In hand mode a fresh frame without one clear hand can extend play only until 0.35 seconds after the last detection. In head mode an ambiguous or missing face freezes play immediately. A stalled camera, hidden tab or gap longer than 0.65 seconds discards unsampled time. Lighting, occlusion and distance affect detection.

## Numerical results and camera privacy

On Windows the application creates `%LOCALAPPDATA%\Superhero Catcher\results\session-<unique-id>.json` when a game finishes, ends manually or restarts. It atomically replaces that session's file as games are added. Other tabs use different files. Closing a tab discards its current unfinished game. Locally, previously recorded games stay on disk. On the public server, numerical files are kept only while the tab is connected and erased after the WebSocket disconnects. Downloading exports all recorded games for that tab. If the automatic save fails, the in-memory table remains available for download while the tab is open.

| Column | Meaning |
|---|---|
| `game` | Game number within this tab, starting at 1 |
| `start_mode`, `end_mode` | 1 for hand, 2 for head |
| `mode_changes` | Number of changes during the game |
| `score`, `level`, `catches`, `misses`, `remaining_lives` | Final game counters |
| `active_seconds` | Time the heroes are moving, including the brief hand-tracking grace period |
| `catch_rate` | Catches divided by catches plus misses, or 0 before any hero is resolved |
| `final_speed` | Automatic level-based speed multiplier at the end of the game |
| `tracking_losses` | Tracking interruptions that freeze play, counted once per interruption |
| `end_reason` | 1 for game over, 2 for manual end, 3 for restart |

The camera preview uses a browser media stream. A Gradio custom HTML component sends JPEG bytes through a same-origin WebSocket (encrypted with WSS when the page uses HTTPS). This path bypasses Gradio's image upload, example and output-file caches. Python decodes the bytes in memory and returns numerical scene data and interface text. The game uses no recorder, camera-file component or request-body logging. The browser draws the game locally. The optional JSON download contains numerical records only. The browser and framework may maintain their ordinary application caches. The WebSocket carries frames outside Gradio image components and file endpoints are blocked; the app writes only numerical JSON and models during setup. Browser and host logs may contain ordinary request metadata.

## Verify locally

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

The automated suite exercises game rules, elapsed time at different update rates, swept catches, simultaneous misses, repeat streak rewards, use of earned lives, automatic centring, adaptive reach, stale samples, tracking recovery, pause and restart, method changes, per-tab isolation, numerical exports, disk-write failure and socket cleanup. Its camera inputs are generated colours and known landmarks.

For the live check, play once with each control. Move left and right and verify the net follows both edges. Leave the frame, cover or stop the camera, and resume after several seconds. Try brief and sustained hand occlusions. Verify that heroes continue through a brief loss, freeze after the grace period and resume without jumping ahead. Change control method during play and verify the preserved score after recalibration. Open a second tab to check independent scores. Finish a game and compare its displayed counters with the JSON. When involving another participant, ask permission first. A child needs an adult present.

### Implementation environment

The Python suite checks same-frame speed transitions, fast spawns and a start from a fresh Gradio session using just **New Game** and simulated camera positions. A separate loopback WebSocket check covered session creation, calibration and interrupted input. Monitoring Python file opens during synthetic play found zero writes during calibration and play. Finishing wrote a temporary file and renamed it to the numerical JSON file. Edge decoded both WAVs and the four-button layout fitted a narrow viewport. Browser-script checks with simulated media covered camera release and reacquisition, duplicate sound events and missing clips.

Gradio 6.32.0 and MediaPipe 1.2.2 are installed in the independent Windows environment. Both local models loaded and processed a blank frame. A translated sample portrait also triggered automatic start and moved the net using the real Face Detector. The complete start sequence with a physical webcam, movement direction, latency and comfortable tuning still need a live play-through.

### Official references

- [Gradio custom HTML components](https://gradio.app/guides/custom-HTML-components)
- [Mounting Gradio in a local FastAPI application](https://gradio.app/docs/gradio/mount_gradio_app)
- [MediaPipe Hand Landmarker for Python](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python)
- [MediaPipe Face Detector for Python](https://ai.google.dev/edge/mediapipe/solutions/vision/face_detector/python)
- [pandas DataFrame JSON export](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_json.html)
