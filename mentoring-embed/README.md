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

Open `config.js` in a text editor and paste in five addresses: the three
Brightspot pages and the two Microsoft Forms links (in Forms: **Collect
responses → copy link**). Save and upload it to the same folder on GitHub.
Until an address is filled in, the button that uses it stays hidden.

---

## Adding new submissions

1. In each Microsoft Form: **Responses → Open results in Excel**, and download
   the file.
2. Open the file in Excel and add a column named **Publish**. Read each new
   row and type `yes` on the ones you approve. Save.
   - Optional: add a column named **Photo links** and paste a public image
     address (for example from Brightspot's media library), one per line.
     Photos uploaded through the form are private to BYU and can't be shown
     directly.
3. In Terminal:
   ```bash
   cd ~/path/to/mentoring-embed
   python3 rebuild.py ~/Downloads/Current.xlsx ~/Downloads/Former.xlsx
   ```
   (one file or both, in any order)
4. On GitHub, open `mentoring-embed/data/`, choose **Add file → Upload
   files**, and upload the changed `faculty.json` and/or `students.json`.

Nothing needs re-pasting in Brightspot. GitHub can take up to about ten
minutes to serve the new version.

**What gets published.** Only rows where the submitter chose "Yes" for
Publication permission AND you typed yes under Publish. The script prints how
many were approved, kept private, and still waiting for review. Names and
emails that Forms records, and the optional contact email, are never copied
into the public files.

**It merges and never wipes.** Entries already in `data/` stay exactly as
they are, and running the script twice adds nothing. To change or remove a
published entry, edit the JSON file directly.

**Never upload the Excel exports to GitHub.** Everything in the repository
is public. Keep exports somewhere outside this folder.

The old Brightspot form exports still work if you need them:
`python3 rebuild.py --faculty old.csv --students old.csv`
