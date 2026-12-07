#!/usr/bin/env python3
"""
rebuild.py - add new submissions to the mentoring archives.
Python 3, standard library only. Nothing to install.

Run it FROM INSIDE the mentoring-embed folder (the one containing
faculty.html and data/). Keep exports and downloaded photos OUTSIDE this
folder: they include private entries and must never go on GitHub.

THE TWO MICROSOFT FORMS. Give it one or both exports, .xlsx or .csv,
in any order; it tells them apart by their columns:

    python3 rebuild.py ~/Mentoring-intake/Current.xlsx ~/Mentoring-intake/Former.xlsx \
                       --photos ~/Mentoring-intake/photos

  Before running, open each export in Excel and add a column named
  Publish. Type yes on every row you have reviewed and approve.

  An entry is published only when BOTH are true:
    - the submitter answered Yes to "Publication permission"
    - its Publish cell says yes
  Its photos are published only if, in addition, "Photo permission"
  is checked. Each row goes to the faculty or student archive, labelled
  Current or Former, from its answer to the first question ("I am a...").

PHOTOS (--photos FOLDER). Put every photo you have downloaded in one
folder (subfolders are fine):
  - Current form: the form's upload folder from OneDrive
    (My files > Apps > Microsoft Forms > <form name>). Matched to entries
    by the file names recorded in the export.
  - Former form: photos from the Box file request or email. Matched by
    the submitter: put them in a subfolder named with the person's full
    name or email (as entered in "Your full name" / "Your email"), or
    start each file name with the person's name.
  Approved photos are copied, resized on a Mac, into images/ in this
  folder. Upload images/ to GitHub along with data/.
  You can also paste public image addresses into a "Photo links" column.

BRIGHTSPOT FORMS (the old ones) still work:

    python3 rebuild.py --faculty old-faculty.csv --students old-students.csv

Either way the script MERGES: entries already in data/*.json are kept
exactly as they are and only new ones are added (a photo that arrives
later is attached to its existing entry). Running it twice adds nothing.
"""

import argparse, csv, json, re, shutil, subprocess, sys, unicodedata, zipfile
from urllib.parse import unquote
import xml.etree.ElementTree as ET
from datetime import timedelta
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------
# Header matching (same behaviour as the Node converter)
# ---------------------------------------------------------------

def norm(s):
    """'Mentor Name / Role' -> 'mentornamerole' for fuzzy header matching."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    return re.sub(r"[^a-z0-9]", "", s.lower())

FACULTY_ALIASES = {
    "submittedAt":     ["Date Submitted", "Submitted", "date-submitted", "submitdate",
                        "Created Date", "Submission Date", "Submit Date"],
    "submitterEmail":  ["email", "Email", "Submitter Email"],
    "mentorName":      ["Mentor name", "mentor-name", "Mentor"],
    "mentorRole":      ["Role or title", "role-or-title", "Role", "Role / title", "Role Title"],
    "disciplines":     ["Disciplines or focus areas", "Disciplines", "Focus areas",
                        "Disciplines/Focus Areas", "Disciplines Focus Areas"],
    "title":           ["Project or activity title", "Title", "Project title",
                        "Project Activity Title"],
    "activityType":    ["Activity type", "activity-type"],
    "venue":           ["Venue publication or event", "Venue", "Venue Publication Event"],
    "date":            ["Date", "Date of activity"],
    "location":        ["Location"],
    "mentees":         ["Mentee names", "Mentees", "Students",
                        "Mentee Names One Per Line Or Comma Separated"],
    "menteeLevel":     ["Mentee levels", "Mentee level", "Level", "Mentee Levels"],
    "menteeCount":     ["Approximate number of mentees", "Number of mentees",
                        "Approx Number Of Mentees"],
    "accomplishments": ["Accomplishments"],
    "notes":           ["Notes"],
    "impactFaculty":   ["Faculty impact", "Impact on faculty", "Faculty Impact"],
    "impactStudent":   ["Student impact", "Impact on students", "Student Impact"],
    "image":           ["Image", "Upload image", "Photo", "Upload Image", "Upload Images"],
    "privateFields":   ["Keep these fields private", "Privacy"],
    "allPrivate":      ["Keep this entire entry private", "Entire entry private",
                        "Mark Entire Entry As Private Admin Only"],
}

STUDENT_ALIASES = {
    "submittedAt":     ["Date Submitted", "Submitted", "date-submitted", "submitdate",
                        "Created Date", "Submission Date", "Submit Date"],
    "submitterEmail":  ["email", "Email", "Submitter Email"],
    "studentName":     ["Your name", "Student name", "Name"],
    "anonymous":       ["Share my story anonymously", "Anonymous", "Share Anonymously"],
    "program":         ["Program"],
    "gradYear":        ["Graduation year", "Grad year", "Expected Actual Graduation Year"],
    "mentorName":      ["Mentor name", "Mentor"],
    "title":           ["Title or short description", "Title", "Short Descriptive Title"],
    "venue":           ["Venue or context", "Venue", "Context", "Venue Context"],
    "location":        ["Location"],
    "date":            ["Date or period", "Date", "Period", "Semester Term Or Date"],
    "narrative":       ["Your story", "Narrative", "Story",
                        "Your Story Tell What Happened Describing The Experience And How "
                        "The Mentor Interacted With You You Can Describe Their Influence On "
                        "You Under The Byu Aims Section If Appropriate Or Here If It Is "
                        "Difficult To Match With One Of The Four Aims"],
    "aimSpiritual":    ["Spiritually strengthening"],
    "aimIntellectual": ["Intellectually enlarging"],
    "aimCharacter":    ["Character building"],
    "aimService":      ["Lifelong learning and service", "Lifelong learning"],
    "image":           ["Image", "Upload image", "Photo", "Upload Images"],
    "privateFields":   ["Keep these fields private", "Privacy"],
    "allPrivate":      ["Keep this entire entry private", "Entire entry private",
                        "Mark Entire Entry As Private Admin Only"],
}

FACULTY_PRIVACY_KEYS = {norm(k): v for k, v in {
    "Mentor name": "mentorName", "Role or title": "mentorRole", "Venue": "venue",
    "Mentee names": "mentees", "Accomplishments": "accomplishments", "Notes": "notes",
    "Faculty impact": "impactFaculty", "Student impact": "impactStudent"}.items()}

STUDENT_PRIVACY_KEYS = {norm(k): v for k, v in {
    "Your name": "studentName", "Mentor name": "mentorName", "Your story": "narrative",
    "Spiritually strengthening": "aim-spiritual", "Intellectually enlarging": "aim-intellectual",
    "Character building": "aim-character", "Lifelong learning and service": "aim-service"}.items()}

AIM_FIELDS = [
    ("aimSpiritual",    "spiritual",    "Spiritually Strengthening"),
    ("aimIntellectual", "intellectual", "Intellectually Enlarging"),
    ("aimCharacter",    "character",    "Character Building"),
    ("aimService",      "service",      "Lifelong Learning and Service"),
]

# ---------------------------------------------------------------
# Small helpers (ports of the Node originals)
# ---------------------------------------------------------------

def split_list(v):
    return [s.strip() for s in re.split(r"[\n;,]+", str(v or "")) if s.strip()]

def is_checked(v):
    s = str(v or "").strip().lower()
    return s not in ("", "false", "no", "off", "0")

def clean_stamp(s):
    """Strip a trailing timezone note like ' (ET)' that breaks date parsing."""
    return re.sub(r"\s*\([A-Za-z]{1,5}\)\s*$", "", str(s or "").strip())

def to_term(date_str):
    """'Mar 2026'-style term for the stats; falls back to the raw string."""
    s = clean_stamp(date_str)
    if not s:
        return ""
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d",
                "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%B %Y", "%b %Y", "%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%b %Y")
        except ValueError:
            pass
    return str(date_str)

def make_id(prefix, parts):
    """Same djb2-style hash as the Node converter, for familiar-looking ids."""
    basis = "|".join(p for p in parts if p).lower()
    h = 5381
    for ch in basis:
        h = ((h << 5) + h + ord(ch)) & 0xFFFFFFFF
    return f"{prefix}-{to_base36(h)}"

def to_base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = digits[r] + out
    return out

def resolve_images(raw):
    """Split a possibly multi-URL upload field; keep public URLs as-is."""
    urls = [p for p in split_list(raw) if re.match(r"^https?://", p, re.I)]
    skipped = [p for p in split_list(raw) if not re.match(r"^https?://", p, re.I)]
    return urls, skipped

def privacy_flags(v, key_map):
    flags = {}
    for label in split_list(v):
        key = key_map.get(norm(label))
        if key:
            flags[key] = True
    return flags

def pub(value, is_private):
    return "" if is_private else (value or "")

# ---------------------------------------------------------------
# CSV -> records
# ---------------------------------------------------------------

def read_records(csv_path, aliases):
    lookup = {}
    for canonical, names in aliases.items():
        for a in names:
            lookup[norm(a)] = canonical
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not rows:
        return [], []
    headers = rows[0]
    col_names = [lookup.get(norm(h), "_" + norm(h)) for h in headers]
    unmapped = sorted({h for h, c in zip(headers, col_names) if c.startswith("_")})
    records = []
    for r in rows[1:]:
        rec = {}
        for i, name in enumerate(col_names):
            v = (r[i] if i < len(r) else "").strip()
            if not rec.get(name):
                rec[name] = v
        records.append(rec)
    return records, unmapped

# ---------------------------------------------------------------
# Entry builders (public build — private entries dropped, flagged
# fields blanked, anonymity honoured)
# ---------------------------------------------------------------

def build_faculty(records, report):
    out = []
    for i, r in enumerate(records):
        if not r.get("mentorName") and not r.get("title"):
            report["blank"] += 1
            continue
        if is_checked(r.get("allPrivate")):
            report["private"] += 1
            continue
        flags = privacy_flags(r.get("privateFields"), FACULTY_PRIVACY_KEYS)
        entry_id = make_id("fac", [r.get("mentorName"), r.get("title"),
                                   r.get("date"), r.get("submittedAt"), str(i)])
        disciplines = split_list(r.get("disciplines"))
        mentees = [] if flags.get("mentees") else split_list(r.get("mentees"))
        impact_f = pub(r.get("impactFaculty"), flags.get("impactFaculty"))
        impact_s = pub(r.get("impactStudent"), flags.get("impactStudent"))
        impact = "\n\n".join(x for x in [
            f"Faculty: {impact_f}" if impact_f else "",
            f"Student: {impact_s}" if impact_s else ""] if x)
        images, skipped = resolve_images(r.get("image"))
        report["img_skipped"] += skipped
        out.append({
            "id": entry_id,
            "createdAt": clean_stamp(r.get("submittedAt")) or datetime.now().isoformat(),
            "mentor": pub(r.get("mentorName"), flags.get("mentorName")) or "Name withheld",
            "mentorRole": pub(r.get("mentorRole"), flags.get("mentorRole")),
            "disciplines": disciplines,
            "discipline": ", ".join(disciplines),
            "title": r.get("title", ""),
            "venueType": r.get("activityType", ""),
            "venue": pub(r.get("venue"), flags.get("venue")) or r.get("title", ""),
            "date": r.get("date", ""),
            "term": to_term(r.get("date")),
            "location": r.get("location", ""),
            "students": mentees,
            "mentees": mentees,
            "menteeLevel": r.get("menteeLevel", ""),
            "menteeCount": r.get("menteeCount", ""),
            "accomplishments": pub(r.get("accomplishments"), flags.get("accomplishments")),
            "notes": pub(r.get("notes"), flags.get("notes")),
            "impactFaculty": impact_f,
            "impactStudent": impact_s,
            "impact": impact,
            "privacyFlags": flags,
            "allPrivate": False,
            "image": images[0] if images else "",
            "images": images,
            "imageName": images[0].split("?")[0].rsplit("/", 1)[-1] if images else "",
        })
    return out

def build_students(records, report):
    out = []
    for i, r in enumerate(records):
        if not r.get("studentName") and not r.get("title"):
            report["blank"] += 1
            continue
        if is_checked(r.get("allPrivate")):
            report["private"] += 1
            continue
        flags = privacy_flags(r.get("privateFields"), STUDENT_PRIVACY_KEYS)
        anonymous = is_checked(r.get("anonymous"))
        entry_id = make_id("stu", [r.get("studentName"), r.get("title"),
                                   r.get("date"), r.get("submittedAt"), str(i)])
        if anonymous:
            display = "Anonymous student"
        elif flags.get("studentName"):
            display = "Name withheld"
        else:
            display = r.get("studentName", "")
        aims = []
        for key, aim, label in AIM_FIELDS:
            text = pub(r.get(key), flags.get("aim-" + aim))
            if text:
                aims.append({"aim": aim, "label": label,
                             "response": text, "private": bool(flags.get("aim-" + aim))})
        images, skipped = resolve_images(r.get("image"))
        report["img_skipped"] += skipped
        venue = r.get("venue", "")
        out.append({
            "id": entry_id,
            "type": "student",
            "createdAt": clean_stamp(r.get("submittedAt")) or datetime.now().isoformat(),
            "studentName": display,
            "anonymous": anonymous,
            "showAnonymous": anonymous,
            "program": r.get("program", ""),
            "gradYear": r.get("gradYear", ""),
            "mentorName": pub(r.get("mentorName"), flags.get("mentorName")),
            "title": r.get("title", ""),
            "venueType": venue,
            "venueDesc": venue or r.get("title", ""),
            "venue": venue,
            "location": r.get("location", ""),
            "date": r.get("date", ""),
            "term": r.get("date", ""),
            "transformative": pub(r.get("narrative"), flags.get("narrative")),
            "aimsResponses": aims,
            "privacyFlags": flags,
            "allPrivate": False,
            "image": images[0] if images else "",
            "images": images,
            "imageName": images[0].split("?")[0].rsplit("/", 1)[-1] if images else "",
        })
    return out

# ---------------------------------------------------------------
# Merge + HTML swap
# ---------------------------------------------------------------

def fingerprint(e, name_key):
    """Content identity across exports (ids include a row index, so they
    aren't stable between differently-sized exports)."""
    return "|".join(norm(clean_stamp(e.get(k, "")))
                    for k in (name_key, "title", "createdAt"))

def merge(existing, new, name_key, report):
    # Older conversions stored timestamps like "…T10:36:43.136 (ET)", which
    # JavaScript's Date() can't parse, so date-sorting misbehaved. Strip the
    # parenthetical on existing entries too; nothing else is touched.
    for e in existing:
        e["createdAt"] = clean_stamp(e.get("createdAt", ""))
    by_fp = {fingerprint(e, name_key): e for e in existing}
    added, report["photos_attached"] = [], 0
    for e in new:
        old = by_fp.get(fingerprint(e, name_key))
        if old is None:
            added.append(e)
        elif e.get("_photo_files") and not (old.get("images") or old.get("image")):
            old["_photo_files"] = e["_photo_files"]     # photo arrived after the entry was published
            report["photos_attached"] += 1
    report["added"] = len(added)
    report["already"] = len(new) - len(added)
    return existing + added

def swap_into_html(html_path, entries, report):
    text = html_path.read_text(encoding="utf-8")
    payload = json.dumps(entries, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")          # keep </script> inert
    new_text, n = re.subn(r"^(\s*var DATA = ).*?;\s*$",
                          lambda m: m.group(1) + payload + ";",
                          text, count=1, flags=re.M)
    if n != 1:
        sys.exit(f"ERROR: could not find the data line in {html_path.name} — "
                 "is this the paste-ready file from the kit?")
    new_text = re.sub(r"\d+ entries embedded\.", f"{len(entries)} entries embedded.",
                      new_text, count=1)
    html_path.write_text(new_text, encoding="utf-8")
    report["html"] = html_path.name

def run_one(kind, csv_path, replace):
    here = Path.cwd()
    name = "faculty.json" if kind == "faculty" else "students.json"
    data_path = here / "data" / name
    if not data_path.exists():
        sys.exit(f"ERROR: {data_path} not found. Run this from inside the mentoring-embed "
                 "folder (the one containing faculty.html and the data/ folder).")
    aliases = FACULTY_ALIASES if kind == "faculty" else STUDENT_ALIASES
    build = build_faculty if kind == "faculty" else build_students
    name_key = "mentor" if kind == "faculty" else "studentName"

    report = {"blank": 0, "private": 0, "img_skipped": []}
    records, unmapped = read_records(csv_path, aliases)
    new_entries = build(records, report)

    existing = [] if replace else json.loads(data_path.read_text(encoding="utf-8"))
    merged = merge(existing, new_entries, name_key, report)

    data_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")

    print(f"\n  {kind.upper()}  ({Path(csv_path).name})")
    print(f"    rows in CSV ............. {len(records)}")
    print(f"    withheld (private) ...... {report['private']}")
    print(f"    new entries added ....... {report['added']}")
    print(f"    already in archive ...... {report['already']}")
    print(f"    total in archive now .... {len(merged)}")
    if unmapped:
        print(f"    unmapped columns ........ {', '.join(unmapped)}")
    if report["img_skipped"]:
        print(f"    non-URL images skipped .. {len(report['img_skipped'])}")
    print(f"    updated ................. data/{name}")

# ---------------------------------------------------------------
# Microsoft Forms exports
# ---------------------------------------------------------------

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

def _col_index(ref):
    n = 0
    for ch in ref:
        if ch.isalpha():
            n = n * 26 + (ord(ch.upper()) - 64)
    return n - 1

def read_xlsx(path):
    """First worksheet of an .xlsx as a list of rows (lists of strings).
    Numbers stay numeric strings; the caller converts date serials."""
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])
                                      ))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        first = wb.find("m:sheets/m:sheet", NS)
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        target = next(r.get("Target") for r in rels if r.get("Id") == first.get(REL))
        target = target.lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        sheet = ET.fromstring(z.read(target))
    rows = []
    for row in sheet.iter("{%s}row" % NS["m"]):
        cells = {}
        for c in row.findall("m:c", NS):
            t = c.get("t"); v = c.find("m:v", NS)
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
            else:
                val = v.text if v is not None and v.text else ""
            cells[_col_index(c.get("r", "A"))] = val
        if cells:
            rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
    return rows

def excel_date(v):
    """Excel serial number -> ISO timestamp; anything else is returned cleaned."""
    try:
        f = float(v)
        if 20000 < f < 80000:
            return (datetime(1899, 12, 30) + timedelta(days=f)).replace(microsecond=0).isoformat()
    except (TypeError, ValueError):
        pass
    s = clean_stamp(v)
    for fmt in ("%m/%d/%Y %H:%M:%S", "%m/%d/%y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%y %H:%M"):
        try:
            return datetime.strptime(s, fmt).isoformat()
        except ValueError:
            pass
    return s

FORMS_ALIASES = {
    "who":             ["I am a...", "I am a"],
    "started":         ["Start time"],
    "completed":       ["Completion time"],
    "publish":         ["Publish"],
    "photoLinks":      ["Photo links", "Photo link"],
    "photos":          ["Photos"],
    "hasPhoto":        ["Do you have a photo to share?", "Do you have a photo to share"],
    "photoPermission": ["Photo permission"],
    "permission":      ["Publication permission"],
    # department records only: used to match photos, never published
    "submitterName":   ["Your full name"],
    "submitterEmail":  ["Your email"],
    "autoName":        ["Name"],          # recorded by the BYU sign-in (current form)
    "autoEmail":       ["Email"],
    # faculty
    "mentorName":      ["Mentor name"],
    "mentorRole":      ["Role or title"],
    "yearsAtBYU":      ["Years at BYU"],
    "disciplines":     ["Disciplines or focus areas"],
    "title":           ["Project or activity title"],
    "activityType":    ["Activity type"],
    "venue":           ["Venue, publication, or event"],
    "date":            ["Date"],
    "mentees":         ["Mentee names"],
    "menteeLevel":     ["Mentee levels"],
    "menteeCount":     ["Approximate number of mentees"],
    "accomplishments": ["Accomplishments"],
    "howMentored":     ["How I mentored"],
    "mentoringKinds":  ["Kinds of mentoring this example shows"],
    "impactStudent":   ["Student impact"],
    "impactFaculty":   ["Faculty impact"],
    "mentoringMeaning": ["What mentoring means to me"],
    # students
    "studentName":     ["Your name"],
    "anonymous":       ["Share my story anonymously"],
    "program":         ["Program"],
    "gradYear":        ["Graduation year"],
    "studentMentor":   ["Your mentor's name"],
    "studentTitle":    ["Title of your experience"],
    "where":           ["Where it happened"],
    "studentDate":     ["Semester, term, or date"],
    "story":           ["Your story"],
    "joy":             ["What it felt like to be mentored well"],
    "gratitude":       ["A thank-you to my mentor"],
    "growth":          ["How I grew"],
    "growthAreas":     ["Areas of growth"],
    "meaning":         ["What being mentored well means to me"],
    "currentPosition": ["Current position"],
    "lookingBack":     ["Looking back"],
}
FORMS_IGNORED = {norm(x) for x in ("ID", "Last modified time", "Contact email")}

def choices(v):
    """Microsoft Forms joins multiple answers with semicolons."""
    return [s.strip() for s in str(v or "").split(";") if s.strip()]

def lines(v):
    return [s.strip() for s in re.split(r"[\n;]+", str(v or "")) if s.strip()]

def yes(v):
    return str(v or "").strip().lower() in ("yes", "y", "true", "x", "1", "ok", "approved") \
        or str(v or "").strip().lower().startswith("yes")

def read_forms_export(path):
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        rows = read_xlsx(path)
    else:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if not rows:
        return [], [], False
    lookup = {norm(a): k for k, names in FORMS_ALIASES.items() for a in names}
    headers = [str(h).strip() for h in rows[0]]
    keys = [lookup.get(norm(h)) for h in headers]
    unknown = sorted({h for h, k in zip(headers, keys)
                      if k is None and h and norm(h) not in FORMS_IGNORED})
    recs = []
    for r in rows[1:]:
        rec = {}
        for i, k in enumerate(keys):
            if k and not rec.get(k):
                rec[k] = str(r[i]).strip() if i < len(r) else ""
        # Who submitted: the typed answers (former form) win; otherwise the
        # BYU sign-in columns (current form). Open forms record "anonymous".
        for k, auto in (("submitterName", "autoName"), ("submitterEmail", "autoEmail")):
            v = rec.pop(auto, "")
            if not rec.get(k) and v and v.strip().lower() != "anonymous":
                rec[k] = v
        recs.append(rec)
    return recs, unknown, "publish" in keys

def forms_faculty(r, status, n):
    kinds = choices(r.get("mentoringKinds"))
    disciplines = choices(r.get("disciplines"))
    mentees = lines(r.get("mentees"))
    created = excel_date(r.get("completed") or r.get("started")) or datetime.now().isoformat()
    images = photo_links(r)
    f, s = r.get("impactFaculty", ""), r.get("impactStudent", "")
    return {
        "id": make_id("fac", [r.get("mentorName"), r.get("title"), created, str(n)]),
        "createdAt": created, "status": status, "source": "msforms",
        "mentor": r.get("mentorName", ""), "mentorRole": r.get("mentorRole", ""),
        "yearsAtBYU": r.get("yearsAtBYU", ""),
        "disciplines": disciplines, "discipline": ", ".join(disciplines),
        "title": r.get("title", ""), "venueType": r.get("activityType", ""),
        "venue": r.get("venue", ""), "date": r.get("date", ""), "term": r.get("date", ""),
        "location": "", "students": mentees, "mentees": mentees,
        "menteeLevel": ", ".join(choices(r.get("menteeLevel"))),
        "menteeCount": r.get("menteeCount", ""),
        "accomplishments": r.get("accomplishments", ""),
        "howMentored": r.get("howMentored", ""),
        "mentoringKinds": kinds,
        "mentoringMeaning": r.get("mentoringMeaning", ""),
        "notes": "", "impactFaculty": f, "impactStudent": s,
        "impact": "\n\n".join(x for x in [f and "Faculty: " + f, s and "Student: " + s] if x),
        "privacyFlags": {}, "allPrivate": False,
        "image": images[0] if images else "", "images": images, "imageName": "",
    }

def forms_student(r, status, n):
    anonymous = yes(r.get("anonymous"))
    created = excel_date(r.get("completed") or r.get("started")) or datetime.now().isoformat()
    images = photo_links(r)
    where = r.get("where", "")
    return {
        "id": make_id("stu", [r.get("studentName"), r.get("studentTitle"), created, str(n)]),
        "type": "student", "createdAt": created, "status": status, "source": "msforms",
        "studentName": "Anonymous student" if anonymous else (r.get("studentName") or "Name not given"),
        "anonymous": anonymous, "showAnonymous": anonymous,
        "program": r.get("program", ""), "gradYear": r.get("gradYear", ""),
        "mentorName": r.get("studentMentor", ""),
        "title": r.get("studentTitle", ""),
        "venueType": "", "venueDesc": where, "venue": where,
        "location": "", "date": r.get("studentDate", ""), "term": r.get("studentDate", ""),
        "transformative": r.get("story", ""),
        "joy": r.get("joy", ""), "gratitude": r.get("gratitude", ""),
        "growth": r.get("growth", ""), "growthAreas": choices(r.get("growthAreas")),
        "meaning": r.get("meaning", ""),
        "currentPosition": r.get("currentPosition", ""), "lookingBack": r.get("lookingBack", ""),
        "aimsResponses": [], "privacyFlags": {}, "allPrivate": False,
        "image": images[0] if images else "", "images": images, "imageName": "",
    }

# ---------------------------------------------------------------
# Photos
# ---------------------------------------------------------------

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".tif", ".tiff"}
WEB_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp"}

def photo_ok(r):
    """Photos may be published only with the submitter's photo permission."""
    v = str(r.get("photoPermission") or "").strip().lower()
    return bool(v) and not v.startswith(("no", "false", "0"))

def wants_photo(r):
    return yes(r.get("hasPhoto")) or bool(str(r.get("photos") or "").strip())

def photo_links(r):
    if not photo_ok(r):
        return []
    return [u for u in lines(r.get("photoLinks")) if re.match(r"^https?://", u, re.I)]

def uploaded_names(cell):
    """File names a Forms export records for an upload question. Newer
    exports store JSON ([{"name": ..., "link": ...}]); older ones store
    links separated by semicolons."""
    cell = str(cell or "").strip()
    if not cell:
        return []
    try:
        data = json.loads(cell)
        if isinstance(data, dict):
            data = [data]
        names = [d.get("name") or unquote(str(d.get("link", "")).split("?")[0].rsplit("/", 1)[-1])
                 for d in data if isinstance(d, dict)]
        return [n for n in names if n]
    except ValueError:
        pass
    return [unquote(u.split("?")[0].rstrip("/").rsplit("/", 1)[-1])
            for u in re.findall(r"https?://[^\s;\"']+", cell)] or \
           [x.strip() for x in cell.split(";") if x.strip()]

def index_photos(folder):
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        sys.exit(f"ERROR: photos folder {folder} not found.")
    return [p for p in folder.rglob("*")
            if p.is_file() and p.suffix.lower() in IMAGE_EXT and not p.name.startswith(".")]

def match_photos(r, files):
    """Files belonging to one response: by uploaded file name (current
    form), else by the submitter's full name or email (former form)."""
    found = []
    for name in uploaded_names(r.get("photos")):
        stem = norm(Path(name).stem)
        hits = [f for f in files if f.name.lower() == name.lower()]
        if not hits and stem:
            # OneDrive often renames uploads "photo_Responder Name.jpg"
            hits = [f for f in files if norm(f.stem).startswith(stem)]
        found += [h for h in hits[:1] if h not in found]
    if found:
        return found
    keys = [k for k in (norm(r.get("submitterName")), norm(r.get("submitterEmail"))) if len(k) >= 5]
    if not keys:
        return []
    for f in files:
        folders = [norm(part) for part in f.parent.parts[-3:]]
        if any(k in folders for k in keys) or any(norm(f.stem).startswith(k) for k in keys):
            found.append(f)
    return sorted(found)

def copy_photo(src, dest_dir, base):
    """Copy one photo into images/. On a Mac, sips makes it a web-friendly
    JPEG no wider than 1600 px (and converts iPhone HEIC files)."""
    dest_dir.mkdir(exist_ok=True)
    if shutil.which("sips"):
        dest = dest_dir / (base + ".jpg")
        res = subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82",
                              "-Z", "1600", str(src), "--out", str(dest)],
                             capture_output=True, text=True)
        if res.returncode == 0 and dest.exists():
            return dest
    if src.suffix.lower() not in WEB_EXT:
        return None                     # e.g. HEIC without sips: browsers can't show it
    dest = dest_dir / (base + src.suffix.lower().replace(".jpeg", ".jpg"))
    shutil.copyfile(src, dest)
    return dest

def run_forms(paths, publish_all, photos_dir=None):
    here = Path.cwd()
    data = {k: here / "data" / f"{k}.json" for k in ("faculty", "students")}
    for p in data.values():
        if not p.exists():
            sys.exit(f"ERROR: {p} not found. Run this from inside the mentoring-embed "
                     "folder (the one containing faculty.html and the data/ folder).")
    files = index_photos(photos_dir) if photos_dir else None
    used, follow_up, no_photo_perm = set(), [], []
    new = {"faculty": [], "students": []}
    for path in paths:
        path = Path(path).expanduser()
        if not path.exists():
            sys.exit(f"ERROR: {path} not found.")
        recs, unknown, has_publish = read_forms_export(path)
        c = dict(rows=len(recs), no_perm=0, not_approved=0, unrouted=0, ok=0)
        if recs and not any(r.get("who") for r in recs):
            sys.exit(f'ERROR: {path.name} has no "I am a..." column, so rows can\'t be sorted into '
                     "faculty and students. Is this a Microsoft Forms export of one of the two forms?")
        for n, r in enumerate(recs):
            who = (r.get("who") or "").lower()
            if not who:
                c["unrouted"] += 1; continue
            if not yes(r.get("permission")):
                c["no_perm"] += 1; continue
            if not (publish_all or yes(r.get("publish"))):
                c["not_approved"] += 1; continue
            status = "former" if ("former" in who or "alum" in who) else "current"
            if "faculty" in who:
                e = forms_faculty(r, status, n); new["faculty"].append(e)
            else:
                e = forms_student(r, status, n); new["students"].append(e)
            c["ok"] += 1
            # photos: only with photo permission; matched against the photos folder
            label = f"{r.get('submitterName') or e.get('mentor') or e.get('studentName')}" + \
                    (f" <{r['submitterEmail']}>" if r.get("submitterEmail") else "") + \
                    f"  ({path.name}: {e.get('title') or 'untitled'})"
            if wants_photo(r) and not photo_ok(r):
                no_photo_perm.append(label)
            elif wants_photo(r) and not e["images"]:
                hits = match_photos(r, files) if files is not None else []
                if hits:
                    e["_photo_files"] = [str(h) for h in hits]
                    used.update(hits)
                else:
                    follow_up.append(label)
        print(f"\n  {path.name}")
        print(f"    responses ........................ {c['rows']}")
        print(f"    approved for publishing .......... {c['ok']}")
        print(f"    kept private (permission = No) ... {c['no_perm']}")
        print(f"    waiting for your review .......... {c['not_approved']}")
        if c["unrouted"]:
            print(f"    skipped (first question blank) ... {c['unrouted']}")
        if not has_publish and not publish_all:
            print('    NOTE: no "Publish" column found, so nothing from this file was published.')
            print('          Add a column named Publish, type yes on approved rows, and run again.')
        if unknown:
            print(f"    columns not recognised (ignored) . {', '.join(unknown)}")

    copied, unconverted = 0, []
    for kind, name_key in (("faculty", "mentor"), ("students", "studentName")):
        existing = json.loads(data[kind].read_text(encoding="utf-8"))
        report = {}
        merged = merge(existing, new[kind], name_key, report)
        for e in merged:
            srcs = e.pop("_photo_files", None)
            if not srcs:
                continue
            out = []
            for k, src in enumerate(srcs, 1):
                dest = copy_photo(Path(src), here / "images", f"{e['id']}-{k}")
                if dest:
                    out.append("images/" + dest.name); copied += 1
                else:
                    unconverted.append(Path(src).name)
            if out:
                e["images"] = out; e["image"] = out[0]
        data[kind].write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        extra = f", photos added to {report['photos_attached']} earlier entr{'y' if report['photos_attached']==1 else 'ies'}" \
                if report.get("photos_attached") else ""
        print(f"\n  {kind.upper()} ARCHIVE: {report['added']} added, {report['already']} already there{extra}, "
              f"{len(merged)} total  ->  data/{kind}.json")

    print()
    if copied:
        print(f"  PHOTOS: {copied} copied into images/ (upload images/ to GitHub too).")
    if unconverted:
        print("  PHOTOS NOT USED, format browsers can't show (run on a Mac, or save as JPEG and run again):")
        for x in unconverted: print("    - " + x)
    if follow_up:
        print("  PHOTO EXPECTED BUT NOT FOUND" + ("" if files is not None else " (run with --photos FOLDER)") + ":")
        for x in follow_up: print("    - " + x)
    if no_photo_perm:
        print('  PHOTOS SKIPPED, "Photo permission" not checked:')
        for x in no_photo_perm: print("    - " + x)
    if files is not None:
        leftover = [f for f in files if f not in used]
        if leftover:
            print(f"  PHOTOS IN THE FOLDER NOT MATCHED TO AN APPROVED ENTRY ({len(leftover)}):")
            for f in leftover[:25]: print("    - " + str(f.relative_to(Path(photos_dir).expanduser())))
            if len(leftover) > 25: print(f"    ... and {len(leftover) - 25} more")

def main():
    ap = argparse.ArgumentParser(description="Add new submissions to the mentoring archives.")
    ap.add_argument("exports", nargs="*", help="Microsoft Forms export(s): .xlsx, or .csv saved from Excel")
    ap.add_argument("--publish-all", action="store_true",
                    help="skip the Publish column: publish every entry whose submitter gave permission")
    ap.add_argument("--photos", help="folder of downloaded photos (OneDrive form uploads, Box, email)")
    ap.add_argument("--faculty", help="old Brightspot faculty form CSV export")
    ap.add_argument("--students", help="old Brightspot student form CSV export")
    ap.add_argument("--replace", action="store_true",
                    help="(Brightspot CSVs only) rebuild from the CSV instead of merging")
    args = ap.parse_args()
    if not (args.exports or args.faculty or args.students):
        ap.print_help()
        sys.exit(1)
    if args.exports:
        run_forms(args.exports, args.publish_all, args.photos)
    if args.faculty:
        run_one("faculty", Path(args.faculty).expanduser(), args.replace)
    if args.students:
        run_one("students", Path(args.students).expanduser(), args.replace)
    print("\n  Done. Upload the changed files in data/ (and images/, if photos were added) to GitHub.\n")

if __name__ == "__main__":
    main()
