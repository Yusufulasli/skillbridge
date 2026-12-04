# Putting SkillBridge Kayseri online (PythonAnywhere free account)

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
Never commit the key to GitHub.

## 3. Database, sample data, static files (Bash console, virtualenv active)

```bash
cd ~/skillbridge
python manage.py migrate
python manage.py load_sample_data      # labelled SAMPLE data only
python manage.py createsuperuser       # use a strong password: /admin/ is reachable from the internet
python manage.py collectstatic --noinput
```

Web tab -> **Static files** -> add: URL `/static/`, Directory `/home/USERNAME/skillbridge/staticfiles`.
Then press the green **Reload** button and open `https://USERNAME.pythonanywhere.com/`.
If the Web tab has a **Force HTTPS** switch, turn it on.

## 4. Updating the live site after new commits

```bash
cd ~/skillbridge && git pull
python manage.py migrate
python manage.py collectstatic --noinput
```
Then press **Reload** on the Web tab.

## Data rules on the live site

- The live database is separate from your laptop. It starts with sample data only.
- Real firm data (for example "Firma A") is entered through `/admin/` only after the firm agreed, with `data_source = real`.
- Never put real firm names, interview notes or personal data on GitHub.
