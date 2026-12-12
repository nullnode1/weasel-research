# =============================================================================
# tools/save_report.py - Let the AGENT decide when to save a report
# -----------------------------------------------------------------------------
# WHY this is a tool and not a keyword check in main.py: the old code ran
# ``_is_report_request()``, a substring test for "kaydet"/"save". Any message that
# merely CONTAINED the word triggered a save — e.g. a long instruction ending in
# "...'raporu kaydet' dememi beklemeden yaz" wrote an empty report and skipped the
# agent entirely. Keyword matching cannot read a sentence; the model can.
#
# So the decision moves to the model, like every other action: if the user asks to
# save the conversation, the model calls this tool. If it is quoting the words
# while asking for something else, it does not.
#
# The tool only ever writes through safe_write_report() (raporlar/ only).
# =============================================================================

import time

from core.security import safe_write_report, sanitize_text


SCHEMA = {
    "type": "function",
    "function": {
        "name": "save_report",
        "description": (
            "Save the current conversation/research so far as a Markdown report. "
            "Call this ONLY when the user actually asks for the conversation to be "
            "saved as a report. Do NOT call it when 'kaydet'/'save' merely appears "
            "inside a quoted instruction or an example phrase. Returns the saved "
            "file path."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string",
                          "description": "Short title for the report (used in the filename and heading)"},
                "content": {"type": "string",
                            "description": "Markdown body of the report (the answer/summary to save)"},
                "question": {"type": "string",
                             "description": "Optional: the question this report answers"},
            },
            "required": ["content"],
        },
    },
}


def run(args: dict) -> str:
    """Write a report into raporlar/. Never raises (registry catches, but be safe)."""
    content = sanitize_text(str(args.get("content", "") or ""), 200_000)
    if not content.strip():
        return ("Nothing to save: 'content' is empty. Write the report body you "
                "want to keep and call save_report again.")

    topic = " ".join(str(args.get("topic", "") or "").split())[:60] or "report"
    question = " ".join(str(args.get("question", "") or "").split())

    stamp = time.strftime("%Y%m%d_%H%M%S")
    slug = "".join(c if c.isalnum() else "_" for c in topic).strip("_")[:40] or "report"

    body = [f"# {topic}", "", f"**Created:** {time.strftime('%Y-%m-%d %H:%M:%S')}"]
    if question:
        body += ["", f"**Question:** {question}"]
    body += ["", "---", "", content, ""]

    try:
        path = safe_write_report(f"chat_report_{slug}_{stamp}", "\n".join(body))
    except Exception as e:
        return f"Could not save the report: {type(e).__name__}: {e}"

    return (f"Report saved to: {path}\n"
            f"Tell the user it was saved and give them this path.")
