from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from digest.db import init_db
from digest.settings import DEFAULT_EMAIL_TEMPLATE, load_settings
from digest.setup_server import _save_settings_payload, serve_setup
from digest.site import _build_archive_page, _build_config_editor, build_local_site, build_site


class SetupSettingsTests(unittest.TestCase):
    def test_archive_and_each_issue_can_be_toggled_and_copied_independently(self):
        drafts = [
            {"date": "2026-12-11", "title": "Latest issue", "html": "<p>Latest body</p>"},
            {"date": "2026-12-04", "title": "Earlier issue", "html": "<p>Earlier body</p>"},
        ]
        archive = _build_archive_page(drafts, [], [], "now", load_settings(None), [])
        self.assertIn('href="#digest-archive">Digest Archive</a>', archive)
        self.assertIn('<details id="digest-archive" class="panel info-panel digest-archive" open>', archive)
        self.assertIn('<summary><h2>Digest Archive</h2></summary>', archive)
        cards = archive.split('<article class="draft-entry">')[1:]
        self.assertEqual(len(cards), 2)
        self.assertIn('<details class="draft-card" open>', cards[0])
        self.assertNotIn('<details class="draft-card" open>', cards[1])
        for draft, card in zip(drafts, cards):
            details, button = card.split("</details>", 1)
            self.assertIn(draft["html"], details)
            self.assertIn(f'aria-label="Copy the {draft["date"]} digest"', button)

    def test_public_archive_and_local_setup_are_separate(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            settings_path, sources_path = root / "settings.json", root / "sources.json"
            address = "private-recipient@example.org"
            feed = "https://example.org/" + "long-feed-path-" * 20
            settings_path.write_text(json.dumps({"distribution": {"recipient_emails": [address]}}))
            sources_path.write_text(json.dumps([{"category": "paper", "name": "Example feed", "url": feed}]))
            drafts = root / "drafts"
            drafts.mkdir()
            (drafts / "2026-12-11.html").write_text("<h1>Sample issue</h1>")

            archive_path = build_site(drafts, root / "public", settings_path, sources_path)
            archive = archive_path.read_text()
            self.assertEqual({path.name for path in archive_path.parent.iterdir()}, {"index.html", ".nojekyll"})
            for title in ("Scope Definition", "Update Cadence", "Paper Sources", "Funding Sources", "Job Sources"):
                self.assertIn(f'<details class="panel info-panel">\n      <summary><h2>{title}</h2></summary>', archive)
            self.assertIn('<details class="draft-card" open>', archive)
            self.assertIn("Sample issue", archive)
            self.assertIn("Example feed", archive)
            for private in (address, feed, "./setup.html", "./items.html"):
                self.assertNotIn(private, archive)

            db_path = root / "digest.db"
            init_db(db_path)
            local_path = build_local_site(db_path, drafts, root / "local", settings_path, sources_path)
            local_archive = local_path.read_text()
            self.assertIn(feed, local_archive)
            self.assertIn("overflow-wrap: anywhere", local_archive)
            self.assertIn("./setup.html", local_archive)
            self.assertIn(address, (local_path.parent / "setup.html").read_text())
            self.assertIn(address, settings_path.read_text())

    def test_setup_cannot_listen_on_public_interfaces(self):
        with self.assertRaisesRegex(ValueError, "only on the local computer"):
            serve_setup(host="0.0.0.0")

    def test_setup_exposes_copy_but_not_html_styling(self):
        settings = load_settings(None)
        setup = _build_config_editor(settings, [])
        archive = _build_archive_page([], [], [], "now", settings, [])
        self.assertIn('id="email-intro"', setup)
        self.assertIn('id="recipient-emails"', setup)
        self.assertNotIn('id="body-template"', setup)
        self.assertNotIn("Email Body Template", archive)

    def test_editing_recipients_does_not_revert_email_layout(self):
        with TemporaryDirectory() as directory:
            settings_path = Path(directory) / "settings.json"
            base = load_settings(settings_path)
            old_page = deepcopy(base)
            old_page["email_template"]["body_template"] = "Stale plain template"
            update = {
                "base": old_page,
                "changes": {"distribution": {"recipient_emails": ["new@example.org"]}},
            }

            with patch("digest.setup_server.SETTINGS_PATH", settings_path):
                saved = _save_settings_payload(update)

            self.assertEqual(saved["distribution"]["recipient_emails"], ["new@example.org"])
            self.assertEqual(saved["email_template"], DEFAULT_EMAIL_TEMPLATE)
            self.assertNotIn("email_template", json.loads(settings_path.read_text()))

    def test_conflicting_copy_edit_requires_reload(self):
        with TemporaryDirectory() as directory:
            settings_path = Path(directory) / "settings.json"
            base = load_settings(settings_path)
            settings_path.write_text(json.dumps({"email_copy": {"intro": "Updated elsewhere"}}))
            with patch("digest.setup_server.SETTINGS_PATH", settings_path):
                with self.assertRaisesRegex(ValueError, "changed since this page loaded"):
                    _save_settings_payload({"base": base, "changes": {"email_copy": {"intro": "My edit"}}})

    def test_old_full_page_save_is_rejected(self):
        with TemporaryDirectory() as directory:
            settings_path = Path(directory) / "settings.json"
            with patch("digest.setup_server.SETTINGS_PATH", settings_path):
                with self.assertRaisesRegex(ValueError, "Outdated Setup page"):
                    _save_settings_payload(load_settings(settings_path))
            self.assertFalse(settings_path.exists())


if __name__ == "__main__":
    unittest.main()
