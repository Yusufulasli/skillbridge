# Putting SkillBridge Kayseri online (PythonAnywhere free account)

## Why PythonAnywhere and not Render

| | PythonAnywhere (free) | Render (free) |
|---|---|---|
| Database | SQLite file on a normal disk: data entered in `/admin/` stays | Disk is temporary: a SQLite file is lost on every deploy/restart. Needs their Postgres, and the free Postgres database expires after a limited time |
| Extra packages | None (Django only) | `gunicorn`, `whitenoise`, a Postgres driver and `dj-database-url`, plus a build script |
| Static files | Mapped in the Web tab, no code change | Needs `whitenoise` |
| Waking up | Always on | Sleeps after a period without visitors; the first visit after that is slow |
| Upkeep | Press the button that extends the web app now and then | None |

For this project (SQLite, small pilot, admin enters data by hand) PythonAnywhere is the easier choice.
Limits change over time: check both services' current free plan pages before starting.

Free "Beginner" account: one web app at `USERNAME.pythonanywhere.com`, two consoles, no SSH.
The free web app expires after a short period; open the **Web** tab regularly and press the button that extends it.

Replace `USERNAME` with your PythonAnywhere user name everywhere below.

## 1. Code and virtualenv (Bash console)

```bash
git clone https://github.com/Yusufulasli/skillbridge.git
ls /usr/bin/python3*                      # pick the newest Python 3 version, e.g. 3.12 -> use it below
mkvirtualenv --python=/usr/bin/python3.12 skillbridge-env
cd ~/skillbridge
pip install -r requirements.txt
```

## 2. Web app

Web tab -> **Add a new web app** -> **Manual configuration** (not "Django") -> same Python version.
Under **Virtualenv** enter `skillbridge-env`. Set **Source code** and **Working directory** to `/home/USERNAME/skillbridge`.

Open the WSGI configuration file (link on the Web tab), delete everything and paste:

```python
import os
import sys

path = '/home/USERNAME/skillbridge'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.environ['DJANGO_DEBUG'] = '0'
os.environ['DJANGO_SECRET_KEY'] = 'PASTE-A-LONG-RANDOM-STRING-HERE'
os.environ['DJANGO_ALLOWED_HOSTS'] = 'USERNAME.pythonanywhere.com'
os.environ['DJANGO_CSRF_TRUSTED_ORIGINS'] = 'https://USERNAME.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Create the random string in a console: `python -c "import secrets; print(secrets.token_urlsafe(50))"`.
Never commit the key to GitHub. The WSGI file lives under `/var/www/`, outside the git repository, so it is never pushed.

The same settings are needed in the **Bash console** (for `migrate`, `createsuperuser`, `check --deploy`).
Put them in the virtualenv's activate hook (also outside the repository):

```bash
cat >> ~/.virtualenvs/skillbridge-env/bin/postactivate <<'EOF'
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY='SAME-LONG-RANDOM-STRING-AS-IN-THE-WSGI-FILE'
export DJANGO_ALLOWED_HOSTS='USERNAME.pythonanywhere.com'
export DJANGO_CSRF_TRUSTED_ORIGINS='https://USERNAME.pythonanywhere.com'
EOF
workon skillbridge-env      # reload the virtualenv so the variables are set
python manage.py check --deploy
```

`check --deploy` should show no errors. The two warnings `security.W004` (HSTS) and `security.W008` (SSL redirect)
are expected: turn on **Force HTTPS** in the Web tab instead.

## 3. Database, sample data, static files (Bash console, virtualenv active)

```bash
cd ~/skillbridge
python manage.py migrate
python manage.py load_sample_data      # labelled SAMPLE data only
python manage.py load_skill_list       # the final 19-skill list (Week 5); run it AFTER load_sample_data
python manage.py createsuperuser       # use a strong password: /admin/ is reachable from the internet
python manage.py collectstatic --noinput
```

Web tab -> **Static files** -> add: URL `/static/`, Directory `/home/USERNAME/skillbridge/staticfiles`.
Then press the green **Reload** button and open `https://USERNAME.pythonanywhere.com/`.
If the Web tab has a **Force HTTPS** switch, turn it on.

## 4. Test the live site

Open each page with your phone and a laptop:

1. `/` home page, `/profil/` (19 skills, from "Teknik resim okuma ve yorumlama" to "İş sağlığı ve güvenliği"), `/eslesmeler/?beceri=1` (cards show hours and experience),
   `/ogretmen/` and `/ogretmen/?alan=welding`, `/firma/`.
2. Send the firm form with a test name such as "Deneme Firma" -> the thank-you page opens.
3. The test listing must **not** appear on `/eslesmeler/` or `/ogretmen/` yet.
4. `/admin/` -> Listings -> filter "Firm approved: No" -> select it -> action "Approve the firms of the selected listings"
   -> now it appears in matching. Then delete the test firm (its listing is deleted with it).
5. Open a page that does not exist (e.g. `/yok/`): you must see a plain "Not Found" page, **not** a yellow Django
   debug page. A debug page means `DJANGO_DEBUG=0` is not set in the WSGI file.

## 5. Updating the live site after new commits

```bash
cd ~/skillbridge && git pull
python manage.py migrate
python manage.py load_sample_data      # safe to repeat: fills new fields on sample listings, adds no duplicates
python manage.py load_skill_list       # safe to repeat: a second run changes nothing
python manage.py load_final_data       # Week 7: MEB skill map + listings of firms that gave permission; hides sample listings
python manage.py collectstatic --noinput
```
Then press **Reload** on the Web tab.

## Data rules on the live site

- The live database is separate from your laptop. It starts with sample data only.
- Real firm data (for example "Firma A") is entered through `/admin/` only after the firm agreed, with `data_source = real`.
- Never put real firm names, interview notes or personal data on GitHub.
