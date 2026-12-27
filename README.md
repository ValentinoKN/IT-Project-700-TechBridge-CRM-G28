# TechBridge CRM · ITP700 Group 28

We built TechBridge for a fictional IT support business. If a customer calls about a quote, the next person who answers should be able to see who the customer is, what was discussed, what the deal is worth and who needs to call back. The CRM keeps that information together.

## Run it on a fresh Windows PC

**[Download TechBridgeCRM.exe for Windows x64](https://github.com/ValentinoKN/IT-Project-700-TechBridge-CRM-G28/releases/download/v1.0.0/TechBridgeCRM.exe)** · [Release and file details](https://github.com/ValentinoKN/IT-Project-700-TechBridge-CRM-G28/releases/tag/v1.0.0)

1. Create a folder called **TechBridge** on your Desktop. Save the EXE there. This is the complete app. You only need a browser. You can skip the source ZIP, Git, Python and Docker.
2. Double-click **TechBridgeCRM.exe**. On the first run, choose and confirm a private password of at least 10 characters. Avoid common or all-number passwords. Setup loads fictional Durban and Umhlanga records.
3. Leave the small TechBridge control window open. It opens the login page in your browser. If the page doesn't open, click **Open CRM** or copy the address shown in the window.
4. Sign in as **`rep`** with the password you just chose. Use **`manager`** to see the whole team. All four accounts start with that same password.
5. Sign out when done. Close the control window to stop the CRM. Closing the browser alone leaves it running. Double-click the EXE again next time.

The EXE is unsigned. Windows may show an unknown publisher warning. Check that the file came from this project's release and compare the SHA-256 below. If the PC blocks it, check with the administrator. Keep Windows protection enabled.

```powershell
Get-FileHash -Algorithm SHA256 .\TechBridgeCRM.exe
```

Run that optional check from the folder containing the EXE. The v1.0.0 hash is
`4F0D8BF60557B271899A543301AD3A145D5DAA0C0293DCA15FD638F8D74F3F5D`.

[Full Windows instructions](INSTALL_WINDOWS.txt)

## Try one customer from start to finish

1. In **Companies**, add a fictional customer. In **Contacts**, add the person you spoke to and select their company.
2. Capture the enquiry in **Leads**. Use **Convert** on an open lead. That creates a linked deal in Prospecting at R0.00. Update the stage and value in **Deals**. Lost or converted leads cannot be converted again.
3. Log a call in **Activities** against either the contact or the deal. Search by note, activity type, the directly linked contact's first or last name, or the linked deal's title.
4. In **Follow-ups**, schedule a call, email or meeting for the contact. You can link an open lead belonging to that contact. Only one follow-up can be pending per contact. Reschedule it, complete it or cancel it.
5. Check the dashboard. It groups pending follow-ups by South African calendar date. A call earlier today still counts as due today. Completing it removes it from the pending figures. Won and lost deals drop out of the open pipeline value.
6. Search **Companies**, **Leads**, **Deals** or **Follow-ups** and select **Export CSV**. The file includes all permitted matches, even when the list has more than one 25-row page.

### Who can see what

| Sign-in | Access |
| --- | --- |
| `rep`, `rep_north` | Each representative works with their own assigned or owned records. |
| `manager` | Can review and update CRM records across the team. |
| `admin` | Can also manage staff accounts through Staff admin. |

A rep can keep the contact already saved on their lead or deal after that contact moves to another rep. This doesn't let them pick unrelated contacts from someone else's list.

## What we integrated

- **Valentino** built the original CRM and led the final integration. We combined the changes in the same views, kept the existing layout and added regression tests.
- **Logan** added [Activities search](https://github.com/ValentinoKN/IT-Project-700-TechBridge-CRM-G28/commit/6ee2c347a20542c811e58ef393d9188887bf086c). It uses the existing access and pagination rules.
- **Ryan** added [follow-up scheduling, status, CSV export and dashboard summaries](https://github.com/ValentinoKN/IT-Project-700-TechBridge-CRM-G28/pull/3). The integration fixed the CSV helper, checked the contact and lead pairing and kept older tasks editable after conversion.
- **Tokelo** contributed [company and contact checks](https://github.com/ValentinoKN/IT-Project-700-TechBridge-CRM-G28/pull/2) and [the saved-contact fix for lead and deal edits](https://github.com/ValentinoKN/IT-Project-700-TechBridge-CRM-G28/pull/4).

The visible additions are the Activities search, Follow-ups menu and forms, shortcuts from contacts and eligible leads, and a dashboard summary. We kept the existing navigation, styles and page layout.

## Records, backups and restore

Press Windows + R and enter `%LOCALAPPDATA%\TechBridgeCRMGroup28` to find the default workspace. It holds `crm.sqlite3`, `local-settings.json` and the `backups` folder. Moving the EXE doesn't move your records.

Use **Back up records** before upgrading. Keep a copy on a separate private device. **Restore backup** replaces the current database, including its accounts. Choose the correct file and type `RESTORE` only when you mean to replace those records. The app checks the file and takes a safety copy first. Sign in with an account from the backup and check a record you recognise. Keep all databases, settings and backups private.

## Run from source or build the app

These steps are for developers. Install **Python 3.12 x64** with the Python launcher. Choose **Code → Download ZIP** and extract it, or clone this repository. Open PowerShell in the folder containing `manage.py` and `requirements-lock.txt`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe launch_crm.py --data-dir .\practice-data
```

This starts the same Windows launcher with a separate practice folder. Close the app before testing or building. The lock file pins Django 5.2.19, Waitress, WhiteNoise and the database dependencies. To run the suite and build your own copy, use the same folder.

```powershell
$env:USE_SQLITE = '1'
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test --verbosity 2 --noinput
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\build_workspace.ps1
```

The single-file build goes to `dist\TechBridgeCRM.exe`. See [developer instructions](docs/DEVELOPMENT.md) for PostgreSQL 16, Docker, migration checks and build details.

| Project files | What they do |
| --- | --- |
| `crm/` | Models, forms, views, routes, admin, migrations and tests |
| `templates/`, `static/` | Pages, styles and local assets |
| `config/`, `manage.py` | Django settings and management commands |
| `launch_crm.py`, `regional_data.py`, `desktop.py` | Windows controls, sample data and database utilities |
| `build_workspace.ps1`, `requirements-lock.txt` | Windows build and pinned dependencies |
| `docs/` | [Technical notes and earlier analysis](docs/README.md) |

## What we tested for v1.0.0

On 27 December 2026, the same **71 tests passed on SQLite and PostgreSQL 16.16**. Each run had 0 failures, errors or skips. Django reported no issues or missing migrations. A new database and a populated SQLite upgrade from CRM migration 0005 to 0007 both passed.

The Windows 11 x64 executable passed 13 automated checks with disposable data. These covered first setup, sign-in, roles, the customer workflow, searches, follow-ups, CSV, backup, restore and restart. The test opened the app's local URL in an isolated Chrome session. We then downloaded the release, matched its SHA-256 to the tested file and checked that the launcher opened Microsoft Edge at the local sign-in page on the same PC. We still need to try a separate clean PC and a disconnected network. PostgreSQL ran on an isolated local server. Docker Compose was not exercised.

## Limits and common fixes

- This is a local project using loopback HTTP. The database and backups have no app-level encryption. Use fictional records. Each PC has its own data. Email entries and follow-ups record work in the CRM without sending messages or reminders.
- **No first-run prompt** usually means this Windows account already has a workspace. Keep it. Use a separate data folder for a new example.
- **Already running or browser closed** means you should return to the control window and click **Open CRM**. The port can change.
- **Can't sign in** means you should check the username and the password chosen for that workspace. An authorised administrator can reset another account.
- **Missing requirements file or build script** usually means PowerShell is in the wrong directory. Open it where `manage.py` is visible. If `py` is missing, install the Python launcher or use your Python 3.12 x64 interpreter path. The downloaded EXE skips these developer steps.
