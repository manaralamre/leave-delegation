# Leave approvals with delegation

When a manager is away, they hand their leave approvals to another manager for a set period.

**Stack:** Python 3.10+, Django 5.2, SQLite, HTML/CSS. No JavaScript framework.

## Run

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open http://127.0.0.1:8000. Run the tests with `python manage.py test`.

## Demo accounts

Password for all accounts: `demo1234`

| User | Role | Reports to |
|---|---|---|
| sara | Manager | - |
| omar | Manager | sara |
| huda | Manager | - |
| khalid, noura | Employee | sara |
| fahad | Employee | omar |
| reem | Employee | huda |

## How to test the delegation dates

`seed` creates the delegation **Sara to Omar**: it starts on the day you run `seed` (D) and the return date is D+5.
Log in as `omar` and change the **Test date** in the bar at the top. It changes the date for your session only.

| Test date | Expected in Omar's approvals |
|---|---|
| D-1 | Sara's requests are hidden (not started) |
| D | Khalid and Noura appear under "Delegated to me" |
| D+4 | Still visible (last active day) |
| D+5 | Hidden (Sara is back) |

A second delegation, Huda to Omar, runs from D+10 with return date D+15.
Run `python manage.py seed` again to reset the data.

## Rules

- A delegation is active when `start_date <= today < return_date`.
- The return date must be after the start date, and a manager cannot delegate to themselves. The database also enforces both.
- The start date cannot be in the past, and one manager cannot have two delegations in the same period.
- Only the employee's manager or an active delegate can approve or reject. The server checks this on every decision (`leave/services.py`).
- Nobody can approve their own leave, even as a delegate.
- Delegations do not chain: a delegate cannot pass on requests delegated to them.
- The manager can still approve while the delegation is active.
- A manager can cancel their own delegation unless it has already ended.

## Structure

- `leave/models.py`: Employee, LeaveRequest, Delegation
- `leave/services.py`: business rules
- `leave/views.py`, `leave/forms.py`, `leave/templates/`: screens
- `leave/lang/`: Arabic and English text (`ar.json`, `en.json`), loaded by `leave/translations.py`

## Settings (environment variables)

`SECRET_KEY`, `DEBUG` (1/0), `ALLOWED_HOSTS`, and `DEMO_MODE` (1/0). `DEMO_MODE=0` hides the demo accounts and turns off the test date.

## Not included

A screen to submit leave requests, and email notifications.
