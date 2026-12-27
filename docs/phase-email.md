# Multiplayer phase alerts

The hosted lobby shows the opt-in form when the Postgres store and all three server settings are present. Players enter a six-digit code to enroll. A code lasts ten minutes or five incorrect attempts. A restart clears pending codes. Turning off alerts clears the address. The verified address is part of the private user snapshot in the existing server document. Existing users default to off. No migration or new database writer is required.

## Render and Resend

Use a sending-only RESEND_API_KEY scoped to mail.playstatecraft.fyi. Publish two Resend templates and set their IDs as RESEND_VERIFY_TEMPLATE and RESEND_PHASE_TEMPLATE. Both use Statecraft <notifications@mail.playstatecraft.fyi>. Use string variables, including for the code to preserve initial zeros. Keep automatic escaping enabled for game names.

| Setting | Subject | Suggested body |
| --- | --- | --- |
| RESEND_VERIFY_TEMPLATE | Confirm your Statecraft email | Enter {{{CODE}}} in Campaign headquarters within 10 minutes to enable multiplayer alerts. If you did not request this, ignore this email. |
| RESEND_PHASE_TEMPLATE | A new Statecraft phase has started | Your campaign {{{GAME}}} has entered {{{PHASE}}}. Open https://playstatecraft.fyi to play. To stop these alerts, open Multiplayer phase emails in Campaign headquarters and choose Turn off. |

Only enable after confirming the HTTPS destination, domain verification and sending allowance. Test with a controlled account and a second human controller. Check delivery, variable substitution, idempotency and insights in Resend. Verify opt-out before enabling wider use.

Alerts are best effort. They run after a successful scheduled phase save and skip inactive games, bots, observers, eliminated players and games with fewer than two human controllers. Each recipient has one idempotency key per game and phase. There is no durable retry queue. Delivery failures and restarts can result in missed alerts. The verification rate limits are in memory for the existing single instance. Removing the key stops new sends.
