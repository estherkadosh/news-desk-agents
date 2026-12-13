# News Desk: צוות סוכנים ליצירת דף חדשות

ארבעה סוכני CrewAI מפיקים דף חדשות בעברית: חוקר אוסף חדשות ומקורות, כותב מכין כתבה, עורך בודק ומחזיר לתיקון לפי הצורך (עד שני סבבים), ומפרסם יוצר דף HTML.

## הקבצים בפרויקט

| קובץ | תפקיד |
|---|---|
| `agents_requirements.txt` | ספריות Python הדרושות לפרויקט. |
| `.env` | מפתח OpenAI (נוצר מקומית, לא מעלים ל-GitHub). |
| `.env.example` | תבנית לקובץ `.env`. |
| `.gitignore` | מניעת העלאת סודות וקבצים זמניים. |
| `CLAUDE.md` | הנחיות ל-Claude Code. |
| `tools.py` | חיפוש כותרות וחדשות ב-Google News RSS. |
| `agents.py` | הגדרת ארבעת הסוכנים. |
| `tasks.py` | הגדרת המשימות ובדיקת העורך. |
| `main.py` | הרצת התהליך וניהול לולאת העריכה. |
| `app.py` | ממשק Streamlit בדפדפן. |

## סדר ההרצה (Windows PowerShell)

**1.1 יצירת סביבה: הכנה לפרויקט (פעם אחת)**

```powershell
py -3.12 -m venv "$env:USERPROFILE\.venvs\ai-course-light"
```

**1.2 הפעלת הסביבה (בכל טרמינל חדש) ובדיקת Python**

```powershell
& "$env:USERPROFILE\.venvs\ai-course-light\Scripts\Activate.ps1"
python --version
```

**2. התקנת הספריות (פעם אחת)**

```powershell
pip install -r agents_requirements.txt
```

**3. הגדרת מפתח API (פעם אחת)**

צרו `.env` על בסיס `.env.example` והכניסו את מפתח ה-API של OpenAI.

**4. בדיקת כלי החיפוש (רשות)**

```powershell
python tools.py
```

**5. הפעלת התהליך**

```powershell
python main.py
```

**6. לחלופין, הפעלה בממשק Streamlit**

```powershell
streamlit run app.py
```

הפלט נשמר ב-`output/news_page.html` ונפתח בדפדפן. אין צורך להריץ את `agents.py` או `tasks.py` בנפרד, מכיוון שהם מיובאים אל `main.py`.

**7. פתיחת ה-html:**
```powershell
ב-windows:
start output\news_page.html
ב-mac:
open output/news_page.html
```

start output\news_page.html

> אם PowerShell חוסם את `Activate.ps1`, אפשר להפעיל את סביבת Python ישירות באמצעות `& "$env:USERPROFILE\.venvs\ai-course-light\Scripts\python.exe" main.py` לאחר התקנת הספריות בסביבה זו.


# הערות
```powershell
crewai traces disable
```
ב-.en להוסיף:
CREWAI_TRACING_ENABLED=false

**8. יציאה מהסביבה**
```powershell
deactivate
```