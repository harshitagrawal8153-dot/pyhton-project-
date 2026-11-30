"""Escapes untrusted text before inserting into HTML templates."""

import html


def escape_html(value) -> str:
    if value is None:
        return ""
    return html.escape(str(value), quote=True)
