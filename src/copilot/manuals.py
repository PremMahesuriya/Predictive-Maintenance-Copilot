"""Titles and links for the manuals listed in docs/manuals.md."""
ARCHIVE = "https://archive.org/download/MManuals/"
FEMP = "https://www1.eere.energy.gov/femp/pdfs/"
MANUALS = {
    "army_machine_tools.pdf": ("Fundamentals of Machine Tools (US Army, 1996)",
                               ARCHIVE + "UsArmyMachinistFundamentals-machineTools1996.pdf"),
    "army_milling.pdf": ("Milling Machine Operations (US Army, 1988)",
                         ARCHIVE + "UsArmyMachinistMillingMachineOperations1998.pdf"),
    "doe_om_ch6.pdf": ("O&M Best Practices, chapter 6 (US Energy Department, 2010)", FEMP + "OM_6.pdf"),
    "doe_om_ch9.pdf": ("O&M Best Practices, chapter 9 (US Energy Department, 2010)", FEMP + "OM_9.pdf"),
}

# Pages about milling machines and their motors, taken from each manual's own chapter headings.
# The other chapters cover drills, grinders, lathes, boilers, cooling towers and so on, and their
# advice can be wrong for a mill. Manuals not named here are used in full.
MILL_PAGES = {
    "army_machine_tools.pdf": range(180, 232),  # chapters 8 and 9, milling
    "army_milling.pdf": range(1, 47),  # all of it, except the exercises at the end
    "doe_om_ch9.pdf": range(109, 119),  # section 9.10, motors, without its reference list
}


def about_mills(chunk):
    pages = MILL_PAGES.get(chunk.source)
    return pages is None or int(chunk.section.removeprefix("page ")) in pages


def describe(chunk):
    title, url = MANUALS.get(chunk.source, (chunk.source, None))
    if url and chunk.section.startswith("page "):
        url += "#page=" + chunk.section.removeprefix("page ")
    return {"title": title, "url": url, "file": chunk.source, "section": chunk.section, "text": chunk.text}
