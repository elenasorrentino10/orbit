# orbit without code: a step-by-step guide

This guide is for people who have never programmed. You will run orbit on your own computer, see this week's drafts, and change when it runs. Allow about 30 minutes the first time.

You don't need to write any code. You will copy two commands and click around in n8n.

## What you need

- A computer with **Docker Desktop** installed ([docker.com](https://www.docker.com/products/docker-desktop/)). It is free for personal use.
- The orbit folder. On the GitHub page, click **Code → Download ZIP** and unzip it.

## 1. Start orbit

1. Open a terminal **inside the orbit folder** (on Windows: open the folder, right-click, *Open in Terminal*).
2. Copy and run:

   ```
   docker compose up -d --build
   ```

   The first time this downloads n8n, which takes a few minutes. When it finishes, two programs are running on your computer:
   - **n8n** at `http://localhost:5678`: the visual automation tool;
   - **orbit-core** at `http://localhost:8000`: the part that decides what is due and writes the drafts.

## 2. Open n8n and create your local account

1. Open `http://localhost:5678` in your browser.
2. n8n asks you to create an owner account. This account exists **only on your computer**, and nothing is sent to n8n's servers.

## 3. Import the two workflows

A workflow is a chain of boxes (n8n calls them *nodes*). orbit ships two, as files in the `workflows` folder.

1. In n8n, click **Create workflow**.
2. Click the **⋯** menu at the top, then **Import from file**, and choose `workflows/01-weekly-digest.json`.
3. Click **Save**.
4. Repeat for `workflows/02-review-form.json`.

> Shortcut: in the terminal, `sh scripts/import-workflows.sh` imports both at once. It first waits until n8n has finished setting up its database.

## 4. Turn on the review form

Open **orbit · review form** and click **Publish** at the top right. This makes the form address work: `http://localhost:5678/form/orbit-review`.

## 5. Run the digest once

1. Open **orbit · weekly digest**.
2. Click **Execute** at the bottom. Each box turns green as it runs.

![weekly digest after a run](img/n8n-weekly-digest.png)

## 6. Review the drafts

1. Open `http://localhost:5678/form/orbit-review`.
2. Choose *Yes*, then **Open drafts**.
3. For each person, choose **Approve** or **Skip**. You can change the text before approving.
4. Click **Save decisions**.

![review form](img/review-form.png)

The approved messages are now at `http://localhost:8000`. **orbit never sends them.** Copy each one into WhatsApp, email or wherever you talk to that person.

## Change things without code

| I want to… | Where | How |
|---|---|---|
| Run on Friday at 18:00 instead | n8n, box **Every Monday 08:00** | Double-click it, change the day and hour, Save. Rename the box too |
| Run it now | n8n, **orbit · weekly digest** | Click **Execute** |
| Stop the weekly run | n8n, **orbit · weekly digest** | Click the arrow next to **Publish** and unpublish it |
| Get the summary on Discord | the `.env` file | See below |
| Change how often I want to hear from someone | `data/demo/contacts.json` | Change `rhythm_days`, for example `14` for every two weeks |
| Use the real date instead of the demo date | the `.env` file | Delete the date after `ORBIT_TODAY=` |

After editing `.env` or `contacts.json`, restart with `docker compose up -d --build`.

## Add Discord (optional)

1. In Discord, open a **private** channel you own: **Edit channel → Integrations → Webhooks → New Webhook**, then **Copy Webhook URL**.
2. In the orbit folder, copy `.env.example` to a new file called `.env`.
3. Paste the address after `DISCORD_WEBHOOK_URL=`.
4. Restart: `docker compose up -d`.

The next digest posts a short summary with the link to the review form. The webhook address is like a password: anyone who has it can post in your channel. Don't share it, and don't upload `.env` anywhere.

## If something goes wrong

| What you see | What it usually means |
|---|---|
| "Problem loading form" | The review form workflow is not published (step 4) |
| A red box on **Build digest** | orbit-core is not running. Run `docker compose up -d` again |
| "Nothing to review" | Run the weekly digest first (step 5) |
| The page at `localhost` doesn't open | Docker Desktop is not running. Start it and wait a minute |

## Stop orbit

```
docker compose down
```

Your n8n workflows and decisions are kept for next time.
