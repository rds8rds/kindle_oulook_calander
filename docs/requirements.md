# Kindle Outlook agenda

- Serve the read-only agenda at the Mac web server's root (`/`). Open the Mac's local Wi-Fi address and port in the Kindle Paperwhite 12th-generation browser.
- Show today and the following two calendar days in the configured time zone. Include all-day and overnight events, ongoing events, and upcoming events. Support recurring meetings and exceptions.
- Use the supplied screenshots as visual references for black-and-white typography, bold event titles, compact time labels, and a status footer.
- Fit one browser viewport without scrolling. Use vertically stacked days in portrait and three columns in landscape. Allocate portrait space across busy days, show a count when events exceed the available space, and keep every date visible.
- Show event titles and times. Omit descriptions, attendee names, and locations from the agenda.
- Highlight the time label of each timed event in progress today with bold white text on a black background. Keep the event title and the rest of the row in their usual style. Recalculate the highlight on each agenda refresh.
- Connect on the Mac through an Outlook-published ICS subscription URL. Store the URL outside the project and keep it on the Mac. Use a clearly labeled sample agenda before connecting.
- While the Kindle agenda is open, reload it from the Mac web server every five minutes. The server checks the Outlook calendar feed for new, changed, or removed events and serves the updated three-day agenda when changes are available.
- Offer a manual refresh. If the Outlook check fails, show an update error and continue displaying the last successfully fetched schedule.
- Target the 7-inch, 300 ppi Kindle Paperwhite. Use the browser viewport as the layout constraint, since browser chrome and CSS pixel scaling affect usable space.
- Verify portrait and landscape fit, empty and busy schedules, recurrence, all-day events, failed updates, and the physical Kindle once available.

## Connection choice

An Outlook ICS subscription is the simplest setup when the account allows publishing. It requires no Microsoft login on the Kindle. Anyone with the published URL can access its published details. For a calendar that must remain private or an account that blocks publishing, Microsoft Graph with delegated authentication is a separate integration.

[Amazon Paperwhite specifications](https://www.amazon.in/All-new-Amazon-Kindle-Paperwhite/dp/B0DKTZ6592) · [Microsoft calendar publishing instructions](https://support.microsoft.com/en-us/outlook/share-your-calendar-in-outlook-com)
