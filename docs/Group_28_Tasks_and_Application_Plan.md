# Group 28 application scope and checks

The Phase 3 plan described a local CRM for an IT support business. This page tracks those requirements against the working program. The earlier planning version is available in Git history.

| Requirement | How it works in v1.0.0 | What to check after changes |
| --- | --- | --- |
| Staff access | Django sign-in and record-level checks in the views | Sign in with two reps. Check a second rep's record is absent from the first rep's lists, direct links and exports. |
| Customer records | A contact belongs to a company. Company names ignore extra spaces at either end and letter case for duplicate checks. | Edit the same company and reject a separate duplicate. Check existing relationships after reassignment. |
| Sales | Converting an eligible lead creates one deal and changes the lead status in one transaction. | Try a second conversion and a lost lead. Check the linked deal retains the correct owner and contact. |
| Activities | A call, email, meeting or note belongs to exactly one contact or deal. | Check a matching search on later pages. Reject both empty and double links. |
| Follow-ups | A scheduled action requires a contact and may link to a lead. A conditional unique constraint limits pending work to one item per contact. | Try a second pending action. Check that completing the first frees the slot. |
| Reports | Dashboard summaries and filtered CSV exports use the signed-in user's scope. | Check South African date boundaries, closed deals and the number of exported rows across pages. |
| Local recovery | The Windows launcher checks, backs up and migrates SQLite. | Restore only a disposable copy for testing. Verify a known field after reopening. |

The project covers customer and sales records. Payments, sending mail, background reminders, synchronising PCs and customer self-service are outside the release.

See [development instructions](DEVELOPMENT.md) for the test commands and [the main README](../README.md) for results and limitations.
