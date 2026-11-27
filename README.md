# Kindle Outlook agenda

A one-page, read-only agenda for the Kindle Paperwhite 12th generation. The Mac serves the page over your local Wi-Fi. The Kindle displays it through its browser. See [project requirements](docs/requirements.md).

## Try the sample

From Terminal in this project folder:

```sh

```

Open [the sample agenda](http://127.0.0.1:8765) on the Mac. Press Control-C in Terminal to stop the server.

## Connect Outlook

1. In Outlook on the web, open **Settings → Calendar → Shared calendars → Publish a calendar**. Select your calendar and a detail level that shares titles. Publish and copy the **ICS** link. Use [Outlook.com](https://support.microsoft.com/en-us/outlook/share-your-calendar-in-outlook-com) or [Outlook for work or school](https://support.microsoft.com/en-us/outlook/share-your-calendar-in-outlook-on-the-web) instructions as appropriate.
2. In Terminal in this project folder, run the following. Paste the ICS link at the hidden prompt, then confirm or enter your display time zone.

   ```sh
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python agenda.py --connect
   .venv/bin/python agenda.py
   ```

3. Put the Mac and Kindle on the same Wi-Fi. Use the **Kindle address** printed by the server in the Kindle browser and bookmark it. If the address contains `<Mac Wi-Fi IP>`, replace that portion with the IP listed under **System Settings → Wi-Fi → Details → TCP/IP**. If macOS asks to allow incoming connections for Python, allow them.

Keep the Mac awake and the server running. You can close Outlook. The agenda polls every five minutes while open, and **Refresh** requests an immediate check, rate-limited to one check every ten seconds. Changes become visible after Outlook includes them in the published feed.

The agenda is served at `/`. Anyone on the local network who can reach the Mac on port 8765 can open it. The ICS link is stored in `~/.config/kindle-agenda/calendar.json`. Anyone with that link can read the details you published. Outlook's **Unpublish** setting revokes the ICS link.

If the account blocks publishing, this version requires a publishable calendar to connect.
