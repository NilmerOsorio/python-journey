# 🚀 Public deployment: Render Free

This guide explains how to put Superhero Catcher online with an address that still works days later. The source code is already in GitHub; Render builds it into a running website. The game page, sounds and live camera connection all come from that one address.

You do not need to know how the internals work, but the settings below must be entered exactly.

| Goal | Choice |
|---|---|
| Website host | Free Render web service |
| Build recipe | `Dockerfile` in this folder |
| Public address | `https://<your-service>.onrender.com` |
| Cost | Free plan, no card needed |
| Availability | Sleeps when idle, then wakes at the same address |

## 🧰 Why Docker is needed

When a player presses **New Game**, the tracker needs a small graphics library from the server's operating system. Render's ordinary Python environment does not include it, so the page loads but tracking fails with:

```text
Tracker unavailable. libGLESv2.so.2: cannot open shared object file
```

Docker solves this by packaging the application together with the libraries it needs. The supplied `Dockerfile`:

- installs the graphics libraries the tracker asks for;
- installs the pinned Python packages from `requirements.txt`;
- downloads both tracking models during the build;
- makes sure only one image-decoding library is used;
- starts the server on the port that Render provides.

Render provides HTTPS, so the browser can use the camera and the live connection stays secure. No paid hardware or permanent disk storage is needed. Keep **no payment method** on the Render account: if limits are exceeded, the service pauses instead of charging you.

> If you already created this service with the Python runtime, open **Settings** and change **Runtime** to **Docker**, then deploy again. The address stays the same.

## 📝 Before you start

- The latest source is pushed to GitHub, including `Dockerfile`, `.dockerignore`, `ui/` and `assets/audio/`.
- Generated folders and local notes are **not** in Git: `models/`, `results/`, `.venv/`, `PROJECT_PLAN.md`, caches and any old Windows executable files.
- No camera images or video are in the repository.
- You can sign in to [Render](https://dashboard.render.com/) with GitHub.
- You have a webcam for the final check.

## ⚙️ Create the web service

1. In Render, choose **New → Web Service** and connect `NilmerOsorio/python-journey`, branch `main`.
2. Enter these settings exactly:

   | Setting | Value |
   |---|---|
   | Root Directory | `03-mediapipe/03-opencv-webcam/02_superhero_catcher` |
   | Runtime | **Docker** |
   | Dockerfile Path | `Dockerfile` |
   | Docker Context | `.` |
   | Build Command | leave empty |
   | Start Command | leave empty |
   | Health Check Path | `/healthz` |
   | Plan | **Free** |
   | Auto Deploy | **Manual Deploy** is recommended |

   **Root Directory** is the important one: it tells Render where this activity lives inside the larger repository. Use forward slashes.

   **Health Check Path** is a simple address Render visits to check that the game is ready. `/healthz` answers with `{"status":"ok"}`.

3. Leave the extra settings alone unless needed:

   - Do not set `PUBLIC_ORIGIN`. Render supplies `RENDER_EXTERNAL_URL` and `PORT` automatically. The game uses them to accept only its own HTTPS address.
   - Leave the worker count at one.
   - The default allows two connected game tabs. If the free service becomes slow, add an environment variable `MAX_CONNECTIONS=1`.

4. Confirm the plan says **Free**, then select **Create Web Service**.
5. Wait for the status to become **Live**, and open the HTTPS address shown in the dashboard. Do not guess the address.

The first build takes a few minutes because Render installs the dependencies and downloads the two models. If tracking still shows `Tracker unavailable`, check that **Runtime** is **Docker** and that the build finished successfully, then select **Manual Deploy → Deploy latest commit** again.

## 🔍 Check the public game

1. Open `https://YOUR-SERVICE.onrender.com/healthz`. You should see `{"status":"ok"}`.
2. Open the address without `/healthz`. The page should load and ask for camera permission when you start.
3. Select **New Game**. Move a hand left and right, then switch to **Head control** in the settings panel and try that too.
4. Check **Stop Camera**, **Resume**, **New Game** and **End Game**.
5. Confirm that 10 catches raise the level, 20 catches in a row add a life, and a miss resets the streak.
6. Open two tabs and confirm their scores and downloads stay separate.
7. Finish a game, download the JSON, then close the tab. The finished results should no longer be available from that closed session.
8. Try from a second device if you have one.

A real webcam is needed for this check. The automated tests can prove the rules work, but they cannot prove that camera tracking feels right in a browser.

## 🔒 Privacy, limits and costs

- Camera frames go to the server for tracking in memory. No images or video are saved, and the preview is drawn in the browser.
- Results are numbers only. On the public site they are kept just for the open tab and removed when it disconnects, restarts, redeploys or sleeps. **Download the JSON before closing the tab.**
- There are no accounts and no permanent results. Browser and host systems may still keep ordinary request metadata, but the game does not log frame contents.
- The Free plan has a small amount of memory and processing power. Two tabs are allowed at once; a third is refused until one closes. If tracking becomes slow, set `MAX_CONNECTIONS=1`.
- If the server restarts, refresh the page. An unfinished game cannot be recovered.
- Render sleeps the service after about 15 minutes without traffic. Waking takes around a minute, and the address does not change.
- Free workspaces have about 750 service hours per calendar month and a modest bandwidth allowance. Without a card, exceeding these limits pauses the service or new builds until the next month; with a card, extra use may be charged.
- Files on Render are temporary. Do not treat the server as permanent storage.

## 🔄 Updates, restarts and stopping

After changing the project, run the tests locally first:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Then review what is staged, commit and push. If automatic deploy is on, the push starts a new build. Otherwise select **Manual Deploy → Deploy latest commit** in Render. A deployment interrupts active games.

Use **Restart service** in the dashboard to restart without changing code. To stop public access, suspend or delete the web service from its Settings page. Deleting the service does not make the GitHub repository private.

## Why other options were not chosen

- Hugging Face now requires payment for a normal CPU Space. Its free GPU spaces are limited and do not suit continuous webcam tracking.
- Gradio share links are temporary and need your own computer to stay on. Gradio's share certificate expired on 28 November 2026, so that route is not suitable for a link opened days later.
- Render with Docker is the only option here that gives a stable HTTPS address without payment or a local process running.

For a description of the game itself and how its parts work together, see [README.md](README.md).
