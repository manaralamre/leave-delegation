# leave-delegation
1. Delivered: a leave approvals app with delegation, manager/delegate permissions, and Arabic (RTL) and English screens.
2. Stack: Python, Django 5.2, SQLite, HTML/CSS. Setup steps and demo accounts are in the README.
3. Test the dates: run "python manage.py seed", log in as omar / demo1234, and change "Test date" at the top. Sara's requests show from the seed day (D) to D+4 and disappear on D+5, the return date.
4. Choice: permission rules are in one file (services.py) and checked on the server for every decision, so hiding a button is not the only protection.
5. Missing or weak: no screen to submit leave requests, no way to cancel a delegation, no email notifications, and tables scroll sideways on phones.
