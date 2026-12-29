# PawMatch 3.0 — אב־טיפוס לימודי

כלי מקומי לשאלה אילו חיות לפגוש קודם ומה לברר במקלט. כל 12 הפרופילים, הכללים והמשקלים בדיוניים. הניקוד אינו הסתברות, אבחון, הבטחת בטיחות או אישור אימוץ.

**מקור:** אב־טיפוס שנוצר בידי AI ב־Cursor על בסיס המפרט שסופק. הוא נועד ללימוד ולבדיקה ולא להגשה כעבודת הסטודנטים. לא נערכה כאן ביקורת סטודנטים. לפי הנחיות הקורס על הצוות להוביל את התכנון והכתיבה בעצמו, לכתוב לפחות חמש פונקציות עיקריות ולהיות מסוגל להסביר את כל הקוד.

## הפעלה ב־Windows / VS Code

חלצו את ה־ZIP או פתחו ישירות את התיקייה שמכילה את `main.py`. להרצה מהתיקייה המקורית ב־PowerShell:

```powershell
Set-Location -LiteralPath 'C:\Users\User\Desktop\bigger folder for proj for CT\proj for CT\PawMatch'
```

נבדקו Python 3.13.9 ו־Kivy 2.3.2. ביצירה ראשונה, מתוך שורש הפרויקט:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

בתיקייה המקורית כבר הוקמה סביבה מקומית. אין צורך להפעיל `Activate.ps1`. ב־VS Code אפשר לבחור ב־Python: Select Interpreter את `.\.venv\Scripts\python.exe`. הרצה:

```powershell
.\.venv\Scripts\python.exe tests.py
.\.venv\Scripts\python.exe main.py
```

בלי Kivy אפשר לבדוק את הליבה גם באמצעות `py -3.13 -S tests.py`. אין להריץ עם `-O`. בסיום תקין מופיע `All PawMatch checks passed.` חלון התצוגה דורש שולחן עבודה ותמיכה גרפית. להתקנה הראשונה נדרשת גישה לחבילות; לאחריה אין שימוש ברשת. אין תמונות להורדה. סגירה או איפוס מאושר מוחקים את מצב ההדגמה. אין חשבונות, שמירת פרטים אישיים או בקשות אימוץ אמיתיות.

## מסלול קצר

1. `Find my match` → `Apartment` → ילדים כן, כלב וחתול לא, אימוץ ראשון כן. בשגרה בחרו 3, שעתיים, 4. בהעדפות בחרו `Dog`, ‏`Medium`.
2. `Find my matches` מציג את Luna עם 100, Berry עם 90 ו־Milo עם 80. פתחו `Details`. בחרו `Compare` בשתי תוצאות שונות ואז `Compare (2/2)`. אם כל המידע לא נכנס, גללו מטה.
3. שמרו את Luna. ב־`Shelter Demo` חפשו D01, לחצו `Search` ואז `Inspect`. שנו ל־`On hold` ואשרו. ב־`Results` היא איננה; ב־`Saved` היא עדיין מסומנת בהמתנה. החזירו אותה ל־`Available`.
4. `Edit answers` מאפשר לתקן בחירות. `Reset Demo` מבקש אישור. הלחיצה על שם היישום מחזירה לדף הבית.

מקלדת: `Tab` ו־`Shift+Tab` למעבר, `Enter` או רווח להפעלה, `Esc` לחזרה או לסגירת אישור. חצים למעלה ולמטה או Page Up / Page Down לגלילה. אפשר להשתמש גם בעכבר ובפס הגלילה.

## איך תשובה נעשית לניקוד?

בחירת `2 h` מעדכנת `draft["available_hours"]`. בהגשה תקינה הבקר מעתיק אותה ל־`submitted`. עבור Nori הדרישה היא 3 שעות. `score_components` מחשבת פער `max(0, 3-2) = 1`, ולכן מתקבלות 20 מ־30 נקודות בטיפול. החתולה לא נפסלת בשל הפער. `explain_match` מספקת לתצוגה ערכים ואזהרה. בהעלאת הזמן ל־3 או ל־4 שעות מתקבלות 30 נקודות, בלי בונוס.

## מפת קבצים

- `main.py` — כניסה ויצירת מצב. `data.py` — מפעל הרשומות הבדיוניות.
- `model.py` — אימות, חיפוש, שמורים וסטטוס. `algorithms.py` — תנאי חובה, ניקוד, מיון, ראיות והשוואה.
- `controller.py` — פעולות ומעברי מסך. `view.py` — Kivy. `portraits.py` — ציור מקומי מקורי בקוד.
- `tests.py` — בדיקות ללא ממשק. `requirements.txt` — התלות הישירה היחידה.
- [תכנון וחוזים](docs/DESIGN.md), [יומן טכני](docs/BUILD_LOG.md), [מדריך בדיקה ולימוד](docs/REVIEW.md), [תבנית דוח](docs/REPORT_TEMPLATE.md), [צילומי חלון](docs/screens/).
