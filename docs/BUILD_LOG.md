# PawMatch 2.0 — יומן בנייה טכני

רישום פעולות שביצע עוזר AI ב־Cursor. אינו יומן סטודנטים, אישור ביקורת או אישור הגשה.

## 2026-12-29 — 0A: בידוד המאגר המקומי

דרישה: לאמת שורשים נפרדים ומטא־נתונים מקומיים לפני כתיבה, לשמר מאגר קיים ולהחריג קבצים מקומיים. קובץ שנוסף: `.gitignore`.

בדיקות PowerShell לקריאה בלבד: `Get-Location`, בדיקת שמות `GIT_*` באמצעות `Get-ChildItem Env:`, בדיקת `GIT_CONFIG_COUNT` ושם המפתח, `Get-Item` ו־`Get-ChildItem` עם `-LiteralPath` ו־`-Force` בנתיבים שנבדקו, ו־`Test-Path` ליעד ולסימני הפניית מטא־נתונים. הבדיקה הראשונה נעצרה עקב הגדרת Git חיצונית. המשתמש התיר במפורש רק את `core.quotePath`. ההגדרה לא שונתה. לא נמצאה הפניה בנתיבים שנבדקו.

פקודות Git שבוצעו בשלבי הבדיקה והאימות, ללא חזרות זהות:

```powershell
$parent = 'C:/Users/User/Desktop/bigger folder for proj for CT/proj for CT'
$old = Join-Path $parent 'SeatWise'
$target = Join-Path $parent 'PawMatch'
git -C "$old" rev-parse --show-toplevel
git -C "$parent" rev-parse --show-toplevel
git -C "$target" rev-parse --show-toplevel
git -C "$target" rev-parse --absolute-git-dir
git -C "$target" rev-parse --path-format=absolute --git-common-dir
git -C "$target" branch --show-current
git -C "$target" remote
git -C "$target" status --short --branch
git -C "$target" ls-files
git -C "$target" status --short
git -C "$target" check-ignore -v -- .venv/Scripts/python.exe __pycache__/test.bin a.pyc a.pyo a.pyd .env .env.local example.zip .pytest_cache/a .idea/a Thumbs.db docs/DESIGN.md assets/pet.png
```

תוצאה: שני השורשים תאמו בדיוק ל־`$old` ול־`$target`. בדיקת ההורה לפני ואחרי הוספת הקובץ החזירה `not a git repository` וקוד 128 כמצופה. ב־PawMatch נמצאה בתחילה רק `.git` מקומית; תיקיית Git והתיקייה המשותפת הן אותה תיקייה. ענף `main` ללא קומיטים, שלטים מרוחקים או קבצים במעקב. לא בוצע אתחול חוזר. אחרי הכתיבה התקבל `?? .gitignore`. כל תשעת הכללים התאימו לדוגמאות; נתיבי התיעוד והנכס לדוגמה לא הוחרגו. אין בדיקת בידוד פתוחה. לא נעשה שינוי ב־SeatWise או בארכיון שלו.

## 2026-12-29 — 0B: טיוטה לביקורת

דרישה: לתכנן את R1–R8 לפי המפרט הנוכחי לפני קוד. נקרא קובץ הנחיות הקורס שסופק. נוצר קודם `docs/DESIGN.md` ולאחריו יומן זה, `docs/BUILD_LOG.md`. הטיוטה כוללת טבלת ציפיות, תרגיל ללא פתרון, מפת נתונים, רצפי אירועים, הצעות לחוזים ומטריצת קבלה.

בדיקות שבוצעו: חיפוש `^\| R[1-8] \|` במסמך התכנון החזיר 8 שורות. `git -C "$target" status --short --untracked-files=all` הראה לפני הוספת היומן את `.gitignore` ואת `docs/DESIGN.md` בלבד, ללא הכנה לקומיט.

פתוח: ביקורת שני הסטודנטים, התרגיל הידני, בחירת החוזה והבדיקות ליחידה הראשונה. לא נכתבו קוד או בדיקות Python, לא הוקמה סביבה, לא נבדקה תאימות Kivy ולא הורצה אפליקציה. אין תוצאות קבלה ל־R1–R8.

## 3.0 — הרצה רציפה בסיוע AI, ללא ביקורת סטודנטים

0A: בדיקות הנתיבים ופקודות `rev-parse`, ‏`branch --show-current`, ‏`remote` ו־`status --short --untracked-files=all` לעיל חזרו על אותן תוצאות. ההורה אינו מאגר (128 צפוי). נמצאו רק שלושת הקבצים ההיסטוריים. נשמר החריג שאושר ל־`core.quotePath`. ‏`python --version` ו־`py -0p`: ברירת המחדל 3.13.9, קיימת גם 3.11.

0B: מסמך הקורס אוסר להחליף את עבודת הצוות בקוד AI. זהו מימוש עזר ללימוד, לא הוכחת עמידה בדרישות הקורס. עודכנו חוזי הביצוע ב־`docs/DESIGN.md`, לרבות שגיאות ושינוי מצב. השלב הבא: בדיקות מצב ונתונים.

1 — R1, R2, R5–R7: `python -m venv .venv`, ואז באמצעות `.\.venv\Scripts\python.exe` (להלן `python`): `python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: kivy`. הותקנה 2.3.2; `python -m pip check` עבר. נכתבו בדיקות ב־`tests.py`, נתונים ב־`data.py` ומודל ב־`model.py`. ‏`python tests.py` נכשל כי `0` שווה ל־`False` בפייתון. לאחר בדיקת טיפוס מפורשת והשלמת המודל, הרצה חוזרת עברה. הבא: דירוג והסבר לשני המינים.

2 — R2–R4: `tests.py`, ‏`algorithms.py`. ‏`python tests.py` נכשל ב־`kids_ok=None` כי הפונקציה החלקית פסלה רק `False`. כעת נדרש `True` מפורש בשדה רלוונטי. הרצה חוזרת עברה כולל סולמות, מדגם נפרד, אזהרות ושורות השוואה. הבא: בקר וזרימת מסכים.

3 — R1, R4–R7: `controller.py`, ‏`tests.py`. ‏`python tests.py` חשף שגיאות משאלות עתידיות כבר בשלב הבית. סינון למפתחות השלב הנוכחי פתר זאת. ההרצה המצטברת עברה, כולל ביטול פעולות, שמורים, חיפוש ורענון השוואה. הבא: בדיקת סיכום תשובות ותצוגת Kivy.

4 — R1–R8: `main.py`, ‏`view.py`, ‏`portraits.py`, ‏`requirements.txt`, ‏`controller.py`, ‏`tests.py`. ‏`python tests.py` נכשל כי הסיכום הציג `True/False` במקום `Yes/No`; לאחר התיקון עבר. `python -m compileall -q main.py view.py portraits.py` עבר. בדיקת `from kivy.core.window import Window` פתחה וסגרה חלון SDL2 עם OpenGL 4.6. זו אינה בדיקת אינטראקציה. הבא: תרחיש משולב ואחריו חלון אמיתי.

5 — R1–R8: נוספו ב־`tests.py` רצף קבלה מלא, טיוטה ששונה בה המין, חוסר מידע ושחזור מאפס תוצאות. `python -S tests.py` עבר כבר בהרצה הראשונה מול הליבה הקיימת. ספירה עם `ast.parse` ו־`ast.walk` מצאה 169 הוראות `assert`, כולן ב־`run_tests`; אופטימיזציה 0. זה אינו מספר התרחישים. בדיקת עורך ללא שגיאות. הבא: בדיקת חלון עם סגירה מתוזמנת מחוץ ליישום.

6 — R1–R8: `python .venv\qa.py` הפעיל את `main.py` כ־`__main__` עם `runpy` וסגירה מתוזמנת חיצונית. ניסיון הצילום הראשון נכשל; תוקן שם הפלט והופעל ציור לפני צילום. בבדיקה חזותית נראו גם דפים ריקים והיסט בין מסכים. ב־`view.py` הופרדו גבולות הגלילה, הושהתה חשיפת המיקוד עד אחרי הפריסה, כותרת הבית מוקמה מחדש והוסדר יישור ההסברים ופסי הניקוד. גודל מינימום הוגדר ב־`main.py` לפני יצירת החלון. בדיקת Shift+Tab נכשלה כש־Back נוצר אחרי Next; סדר היצירה תוקן. הרצה מלאה חוזרת הסתיימה בקוד 0; Shift+Tab הגיע ל־Next וגלל אליו, ורווח הפעיל אימות. `python tests.py` עבר.

נבדקו צילומי Kivy של הבית, שדות ריקים, סיכום, תוצאות, פירוט, השוואה וטבלה בגלילה, מקלט ואישור, חיפוש ריק וחריגה כפולה בגדלים 1200×800, 1000×720 ו־760×560 (לא כל מסך בכל גודל). חמש דוגמאות תחת `docs/screens`. בוצעו אירוע מצביע מדומה דרך החלון, אירועי מקלדת וקריאות לכפתורים דרך `on_release`. נבדקו גם ביטול ואישור סטטוס ואיפוס, הסרת סימנייה לא זמינה, שינוי העדפה והתאוששות מאפס תוצאות. לא בוצעה בדיקה ידנית של כל המסלול עם התקני קלט פיזיים או במחשב שני. הבא: תיעוד, אריזה ובדיקה מבודדת.

7 — מסירה מקומית לבדיקה: נכתבו `README.md`, ‏`docs/REVIEW.md`, ‏`docs/REPORT_TEMPLATE.md` ועודכן `docs/DESIGN.md`. נבדקו ייבואי הליבה והפלט לדוגמה. נוצרה סביבה חדשה באמצעות `python -m venv .venv\clean` עם Python המערכת; בתוכה `python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: -r requirements.txt` ו־`python -m pip check` עברו. זו סביבה חדשה על אותו מחשב, לא התקנת Windows חדשה.

הפקודה `.\.venv\Scripts\python.exe .venv\package_check.py` יצרה `PawMatch-prototype.zip` מרשימה מפורשת של 19 קבצים: שמונה קובצי Python, דרישות, README, ארבעה מסמכים וחמישה צילומים. קובצי העזר הזמניים לא נכללו. נבדקו שמות, CRC והתאמה לבתים המקוריים. בתיקיית חילוץ חדשה בתוך `.venv`, ללא `PYTHONPATH`, הופעל המפרש הנקי עם `-E -s -S tests.py` ועם `-E -s tests.py`. שתיהן עברו. `-I` עם רתמת החלון במצב `smoke` הפעיל את `main.py` המחולץ, זיהה את דף הבית וסגר אוטומטית. מסלול הממשק המלא נבדק במקור, לא בחילוץ. לאחר עדכון היומן יש לארוז ולאמת שוב עם `PAW_REPACK=1` ברתמה המקומית.

בדיקות Git חוזרות אישרו את שני השורשים, `.git` מקומי, `main`, הורה שאינו מאגר, ללא remotes, ללא הכנה לקומיט ועם תשעת כללי ההתעלמות. אין טענה לאישור סטודנטים או להגשה. המשך אנושי: בדיקות ידניות לפי `REVIEW.md`, מימוש עצמאי לפי הנחיות הקורס ותיעוד מדויק של השימוש בכלים.
