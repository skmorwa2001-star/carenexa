# Hackathon deployment (Render)

Demo instance for judges. Uses sample data and one-click demo accounts.
Do not use it with real patient information.

## Deploy

1. Create a GitHub repository and push this project to it (the root must contain `render.yaml` and `Dockerfile`).
2. Go to https://dashboard.render.com, sign in with GitHub, and choose **New > Blueprint**.
3. Select the repository. Render reads `render.yaml`. Click **Apply**.
4. Wait for the build (3 to 6 minutes). The service is ready when the status shows **Live**.
5. Open the URL Render shows (for example `https://carenexa.onrender.com`).

## Check before submitting

- `https://<your-url>/api/v1/health` returns a healthy status.
- The sign-in page shows the four demo buttons.
- Senior demo: raise SOS. Family demo: the alert appears and can be acknowledged.
- Switch the language to Hindi or Spanish.

## Notes for judges

- Free instances sleep after 15 minutes of inactivity. The first load can take about 30 to 60 seconds. Open the link once before the demo.
- The database resets whenever the service restarts or redeploys. Accounts are recreated automatically on startup.
- Demo sign-in is enabled (`CARENEXA_DEMO=1`) so judges can try every role in one click. Turn it off after judging by setting `CARENEXA_DEMO` to `0` in the Render dashboard.

## Demo script (about 2 minutes)

1. Sign-in page: show the demo buttons and the language selector. Switch to Hindi.
2. Senior (Margaret): show the big medicine buttons and the "Read my day aloud" button. Press **SOS**, then confirm.
3. Family (Sarah): show the active alert and acknowledge it.
4. Caretaker (Priya): tick off a medicine and a task.
5. Doctor (Dr. Patel): open the flagged patient, show vitals, and add a clinical note.
6. Explain: passwords are hashed with bcrypt and role permissions are enforced by the API. Login rate limiting and account lockout are not implemented, and access tokens last 24 hours by default. Use demo accounts only; never enter real patient information.

## Paid option

Render's Starter plan (about $7/month) removes the sleep delay, which helps during live judging.
