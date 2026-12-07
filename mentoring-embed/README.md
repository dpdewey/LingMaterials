# Mentoring archive

Three pages, hosted on GitHub Pages and shown inside Brightspot with an iframe module.

| File | Embed it on | What it shows |
|---|---|---|
| `hub.html` | the general Mentoring page | The purpose of the archive and a door to each side |
| `faculty.html` | the faculty page | What mentors did, the kinds of mentoring, and what mentoring means to them |
| `students.html` | the student page | Stories, thank-you notes to mentors, and how students grew |

Everything else is support: `config.js` (addresses), `data/` (the entries),
`assets/` (styles and scripts), and `rebuild.py` (adds new submissions).

Several sections appear on their own once entries from the new forms arrive:
"What mentoring means to us" and "Kinds of mentoring" on the faculty page,
"Thank you" and "What it means to be mentored well" on the student page, the
Current / Former filter, and the quotation on each hub card. Until then they
stay hidden, so the pages never show an empty section.

---

## 1. Put the folder on GitHub (no git needed)

1. Unzip this folder. Keep the name `mentoring-embed`.
2. On github.com, open your `LingMaterials` repository (any repository with
   GitHub Pages turned on works).
3. **Add file → Upload files**, drag the whole `mentoring-embed` folder in,
   and click **Commit changes**. If an older `mentoring-embed` folder is
   already there, delete it first so old files don't linger.
4. After a minute or two the pages are live at
   `https://dpdewey.github.io/LingMaterials/mentoring-embed/hub.html`
   (and `faculty.html`, `students.html`). Open each in your browser to check.

## 2. Embed in Brightspot

On each of the three Brightspot pages add an **iframe module** with the
matching address and a title. If the module offers auto-height / resize,
turn it on; otherwise give it a generous fixed height (about 1600).

## 3. Fill in config.js (once)

The two Microsoft Forms links are already filled in. Open `config.js` in a
text editor, paste the three Brightspot page addresses in place of
`PASTE-URL-HERE`, save, and upload it to the same folder on GitHub. Until an
address is filled in, the button that uses it stays hidden.

---

## Adding new submissions

Keep everything you download in one private folder **outside**
`mentoring-embed`, for example `~/Mentoring-intake/`.

1. **Export both forms.** In each form: **Responses → Open results in
   Excel**, and save the file in `~/Mentoring-intake/` (for example
   `Current.xlsx` and `Former.xlsx`). A CSV saved from Excel works too.
2. **Approve entries.** In each file, add a column named **Publish** and type
   `yes` on every row you approve. Save.
3. **Gather photos** into `~/Mentoring-intake/photos/` (subfolders are fine):
   - *Current form:* in OneDrive, open **My files → Apps → Microsoft Forms →**
     the form's folder, download it, and unzip it into `photos/`. The script
     matches these to entries by the file names recorded in the export.
   - *Former form:* download new files from the Box file request (and any
     emailed to lingoffice@byu.edu). Put each person's photos in a subfolder
     named with their full name or email, exactly as they typed it in "Your
     full name" or "Your email" (for example `photos/Box/Jane Smith/`), or
     start each file name with their name.
4. **Run the script** in Terminal:
   ```bash
   cd ~/path/to/mentoring-embed
   python3 rebuild.py ~/Mentoring-intake/Current.xlsx ~/Mentoring-intake/Former.xlsx --photos ~/Mentoring-intake/photos
   ```
5. **Upload to GitHub.** Open `mentoring-embed/` on GitHub, choose **Add file
   → Upload files**, and drop in the changed `data/` files and the `images/`
   folder (if photos were added). Commit.

Nothing needs re-pasting in Brightspot. GitHub can take up to about ten
minutes to serve the new version.

**What gets published.** An entry is published only if the submitter chose
"Yes" for Publication permission AND you typed yes under Publish. Its photos
are published only if "Photo permission" is also checked. Names and emails
(from the BYU sign-in on the current form, or "Your full name" / "Your email"
on the former form) are used only to match photos and to list follow-ups in
your Terminal. They are never copied into the public files.

**The script's report** ends with three lists:
- *Photo expected but not found:* the person said they had a photo, but none
  matched. Their name and email are shown so you can follow up, or so you can
  rename or move the file and run again.
- *Photos skipped:* photos exist but "Photo permission" wasn't checked.
- *Photos not matched:* files in the folder that didn't belong to any
  approved entry, usually a misnamed Box upload.

**Photos that arrive later** (a Box upload a week after the entry went up)
are attached to the existing entry the next time you run the script.

**Photo size.** On a Mac, the script turns each photo into a web-friendly
JPEG no wider than 1600 pixels, converting iPhone HEIC files too. On other
computers it copies JPEG and PNG files as they are and lists any HEIC files
it couldn't use.

**It merges and never wipes.** Entries already in `data/` stay exactly as
they are, and running the script twice adds nothing. To change or remove a
published entry, edit the JSON file directly.

**Never upload the exports or the photos folder to GitHub.** Everything in
the repository is public, including unapproved entries and photos.

The old Brightspot form exports still work if you need them:
`python3 rebuild.py --faculty old.csv --students old.csv`
