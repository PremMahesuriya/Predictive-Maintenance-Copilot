# Manual shortlist

Status: approved on 2026-12-26. Manuals 1 to 3 are in use. Manuals 4 to 6 are still to be added.

## File names

Save each file in `data/manuals/` under this name, because `eval/questions.jsonl` refers to it.

| Manual | File name | Status |
|---|---|---|
| 1 | `army_machine_tools.pdf` | In use |
| 2 | `army_milling.pdf` | In use |
| 3, chapter 6 | `doe_om_ch6.pdf` | In use |
| 3, chapter 9 | `doe_om_ch9.pdf` | In use |
| 4 | `osha_fluids.pdf` | Save by hand: open the page and print to PDF |
| 5 | `osha_lockout.pdf` | Save by hand |
| 6 | `manufacturing_processes.pdf` | Save by hand |

The OSHA and textbook sites refuse scripted downloads, so use a normal browser for 4 to 6.

## Approved list

| # | Manual | Size | Useful for | Terms |
|---|---|---|---|---|
| 1 | [TC 9-524, Fundamentals of Machine Tools](https://archive.org/download/MManuals/UsArmyMachinistFundamentals-machineTools1996.pdf), US Army, 1996 | 310 pages, 6.9 MB | Milling, cutting speeds, dull cutters, coolant, spindles, overheating | US government work. No copyright or distribution notice found |
| 2 | [OD1644, Milling Machine Operations](https://archive.org/download/MManuals/UsArmyMachinistMillingMachineOperations1998.pdf), US Army, 1988 | 52 pages, 1.6 MB | Milling setup, speeds, spindle, lubrication | Same as 1 |
| 3 | O&M Best Practices Guide 3.0, US Department of Energy, 2010: [chapter 6](https://www1.eere.energy.gov/femp/pdfs/OM_6.pdf) and [chapter 9](https://www1.eere.energy.gov/femp/pdfs/OM_9.pdf) | 35 + 161 pages, 4.4 MB | Motors, bearings, belts, vibration, sensors | [Energy Department policy](https://www.energy.gov/web-policies): government information is public domain. Written by a contractor, and some figures belong to others |
| 4 | [Metalworking Fluids Best Practices Manual](https://www.osha.gov/metalworking-fluids/manual), OSHA | Web page | Coolant concentration, filtration, sump cleaning | [Labor Department policy](https://www.dol.gov/general/aboutdol/copyright): federal material is generally public domain. Three or more figures belong to others |
| 5 | [OSHA 3120, Lockout/Tagout](https://www.osha.gov/Publications/osha3120.pdf), 2002 revision | 45 pages | Safe shutdown before repair | Same policy as 4 |
| 6 | [Manufacturing Processes 4-5](https://open.umn.edu/opentextbooks/textbooks/manufacturing-processes-4-5), LamNgeun Virasak, Open Oregon | Not checked | Milling, tramming, speeds and feeds | CC BY 4.0 except where noted. Credit the author |

## Rules for using them

- Keep the files out of Git. The repository will hold this list and the links, not copies.
- Use the text only, not the figures.
- "Public domain" here means US law. Other countries may treat US government works differently.

## Limits

- None of these covers a specific modern CNC machine, so the advice will be general.
- The Army manuals are old. Safety steps should come from the OSHA documents.
- 62 of the 310 pages in TC 9-524 have little or no text, probably because they are figures.
- The exact words "tool wear" don't appear in the PDFs checked (1, 2, 3 and 5). TC 9-524 says "dull"
  instead, so the current keyword search may miss it. That makes it a good test for Phase 3.
- The textbook site blocked automated reading, so its terms come from search results and its
  chapters are unread. It may need downloading by hand.

## Rejected

| Source | Reason |
|---|---|
| Haas, Grizzly, Tormach and Wilton manuals | Best match for the topic, but no reuse licence found |
| Navy Machinery Repairman, 1990 | 46 MB scan, terms not stated, overlaps with 1 |
| OSHA-funded mill trainer script | Written by a grant holder, reuse terms not stated |
| NIOSH 98-116 | Public domain, but overlaps with 4 and the site blocked access |
