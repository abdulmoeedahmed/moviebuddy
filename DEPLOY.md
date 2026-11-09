# Deploying MovieBuddy to the cloud

The result is one permanent link, `https://moviebuddy-xxxx.onrender.com`, that works on any
device and any internet connection, even with this PC switched off.

| Piece | Service | Cost |
|---|---|---|
| Code | GitHub (private repository) | Free |
| Database | Neon PostgreSQL | Free tier |
| Website + API | Render web service (Docker) | Free tier |

Everything on the code side is already prepared:
- `Dockerfile` builds the React site and packages it with the FastAPI API.
- `render.yaml` tells Render how to run it.
- `database/setup-cloud.cmd` sets up the cloud database.

You only need to create the accounts and paste two values. It takes about 20 minutes.

---

## Step 1: Put the code on GitHub

1. Create a free account at <https://github.com/signup>.
2. Open a terminal in the `MovieBuddy` folder and sign in to GitHub (a browser window opens; approve it there):
   ```
   gh auth login --web --git-protocol https
   ```
3. Create a **private** repository and upload the code:
   ```
   gh repo create moviebuddy --private --source . --push
   ```
   Only MovieBuddy's files are uploaded. Secrets (`.env`), dependencies and the unrelated
   files in this folder are excluded by `.gitignore`.

## Step 2: Create the database on Neon

1. Sign up at <https://neon.tech> (you can use "Continue with GitHub").
2. Create a project:
   - Name: `moviebuddy`
   - PostgreSQL version: 17 or newer
   - Region: the closest available, e.g. **AWS Asia Pacific (Singapore)**
3. On the project dashboard, click **Connect** and copy the **connection string**. It looks like
   `postgresql://neondb_owner:…@ep-….aws.neon.tech/neondb?sslmode=require`.
   This contains the database password, so keep it private.
4. Double-click **`database/setup-cloud.cmd`**:
   - paste the connection string (right-click pastes)
   - it creates the tables, loads the Karachi data and runs the constraint tests
   - then enter an admin e-mail and choose a **new** password (8+ characters, with a letter and a number)

## Step 3: Run the website on Render

1. Sign up at <https://render.com> with **GitHub**.
2. Click **New → Blueprint**, choose the `moviebuddy` repository and click **Connect**.
   Render reads `render.yaml` and shows one web service called `moviebuddy`.
3. It asks for **DATABASE_URL**: paste the same Neon connection string. Then click **Apply**.
4. The first build takes about 5–10 minutes. When it says **Live**, open the link at the top
   of the service page (`https://moviebuddy-….onrender.com`).
5. Check it works:
   - `…/health` should show `{"status":"ok","database":"ok"}`
   - the home page should list this week's films
   - sign in at `…/login` with the admin account from Step 2, then open **Admin**

That link now works from any phone or laptop.

---

## Day-to-day

| Task | How |
|---|---|
| **Update the site** | Change code on this PC, then run `git add -A`, `git commit -m "describe change"` and `git push`. Render redeploys automatically. |
| **Add films, cinemas, shows** | Use the Admin dashboard on the live site. |
| **Sample showtimes running out** | Seed shows cover 7 days from setup. Double-click `database/refresh-shows-cloud.cmd` to roll them forward a week, or schedule real shows in Admin → Shows. |
| **Reset an admin password** | Don't re-run `setup-cloud.cmd`, because it wipes the data. Instead, in a Command Prompt in the `backend` folder, run `set "DATABASE_URL=<neon string>"`, then `.venv\Scripts\python.exe -m app.scripts.create_admin --email you@example.com --show`. |

## Free-tier limits to know

- **Render free services go to sleep after about 15 minutes without visitors.** The next visit
  takes 30–60 seconds while it wakes up, then it's fast again. Render's paid "Starter" plan
  stays awake.
- Neon's free tier includes 0.5 GB of storage, far more than MovieBuddy needs, and its database
  also sleeps when idle (it wakes within a second or two).
- Payments are still simulated. Don't take real money until a payment gateway is integrated.

## Running locally (unchanged)

Double-click `start-moviebuddy.cmd`. It uses the local PostgreSQL database on this PC, which is
separate from the cloud database.
