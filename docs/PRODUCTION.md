## Free Deployment Guides (Zero Cost)

> **Important Note on SQLite in Free Cloud Hosting:** Free containers have **ephemeral (temporary) storage**. Whenever the app sleeps/restarts, uploaded CSV tables are reset. Users simply upload their CSV again to start analyzing immediately — zero database billing or setup needed!

### Option A: Streamlit Community Cloud (Recommended — Easiest & 100% Free)

Takes ~3 minutes and gives you a public `https://your-app.streamlit.app` link:

1. Create a free account at [github.com](https://github.com) and create a **public** (or private) repository named `TalkToData`.
2. Upload/push the **contents** of the `TalkToData/` folder to that repo:
   ```bash
   cd TalkToData
   git init
   git add .
   git commit -m "Initial TalkToData deploy"
   git branch -M main
   git remote add origin https://github.com/<your-username>/TalkToData.git
   git push -u origin main
   ```
   _(Double-check `requirements.txt`, `app.py`, `.streamlit/config.toml`, `database/`, and `modules/` are at the root of the repo. `.gitignore` already excludes `.venv/` and `_.db`.)\*
3. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
4. Click **New app** → select your repository (`<your-username>/TalkToData`), branch `main`, and **Main file path**: `app.py`.
5. Click **Deploy!** Streamlit installs `requirements.txt` automatically and launches your live app in ~1–2 minutes.

### Option B: Hugging Face Spaces (Free Tier)

1. Sign up at [huggingface.co](https://huggingface.co).
2. Click **New Space** → choose a name, select **Streamlit** as the SDK, and select **Free (CPU Basic)** hardware.
3. Upload the files inside `TalkToData/` (including `app.py`, `requirements.txt`, `.streamlit/config.toml`, `database/`, `modules/`).
4. Hugging Face builds and publishes a live public URL automatically.

### Option C: Render (Free Web Service)

1. Push `TalkToData/` to GitHub (same as Option A).
2. Go to [render.com](https://render.com) → **New +** → **Web Service** → connect your GitHub repo.
3. Configure:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
   - **Instance Type:** Free
4. Click **Create Web Service**. (Free instances spin down after ~15 min of inactivity and wake up in ~30–60 seconds on the next visit.)

### Keeping Deployments Clean

- Never commit `.venv/`, `__pycache__/`, or `data/*.db` files.
- Never hardcode secrets — TalkToData V1 needs **zero** environment variables or API keys.
- To update your live app after editing code, simply `git add . && git commit -m "Update" && git push` — Streamlit Cloud, Hugging Face Spaces, and Render redeploy automatically.
