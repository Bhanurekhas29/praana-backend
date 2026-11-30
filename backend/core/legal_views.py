"""Public web pages for the store listings: Privacy Policy, Terms, and how to delete an account.
The text comes from legal.json, which is written from the app's own src/lib/legal.ts (npm run export-legal)."""
import json
from pathlib import Path
from urllib.parse import quote

from django.shortcuts import render

LEGAL = json.loads((Path(__file__).resolve().parent / "legal.json").read_text(encoding="utf-8"))


def blocks(lines):
    """Turn the lines of a section into paragraphs and bullet lists."""
    out = []
    for line in lines:
        if line.startswith("- "):
            if out and out[-1]["list"]:
                out[-1]["items"].append(line[2:])
            else:
                out.append({"list": True, "items": [line[2:]]})
        else:
            out.append({"list": False, "text": line})
    return out


def doc_page(request, key, other_path, other_label):
    doc = LEGAL[key]
    sections = [{"n": i + 1, "title": s["title"], "blocks": blocks(s["body"])} for i, s in enumerate(doc["sections"])]
    return render(request, "legal/doc.html", {
        "title": doc["title"], "intro": doc["intro"], "sections": sections, "updated": LEGAL["updated"],
        "company": LEGAL["company"], "email": LEGAL["support_email"], "other_path": other_path, "other_label": other_label,
    })


def privacy_page(request):
    return doc_page(request, "privacy", "/terms/", "Terms & Conditions")


def terms_page(request):
    return doc_page(request, "terms", "/privacy/", "Privacy Policy")


def delete_account_page(request):
    email = LEGAL["support_email"]
    subject = quote(f"Delete my {LEGAL['company']} account")
    body = quote("Please delete my Praana account.\n\nThe email I signed up with: \n")
    return render(request, "legal/delete.html", {
        "company": LEGAL["company"], "email": email, "updated": LEGAL["updated"],
        "mailto": f"mailto:{email}?subject={subject}&body={body}",
    })
