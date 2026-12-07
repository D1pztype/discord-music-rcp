# Privacy Policy — Discord Music RPC

**Last Updated:** December 7, 2026

Your privacy is important to us. This Privacy Policy explains how **Discord Music RPC** (Application ID: `1579503985319215228`, referred to as "the Application") handles information when you use it.

---

## 1. Data We Do NOT Collect
Discord Music RPC runs **100% locally** on your Windows device. We do **not** collect, store, log, or transmit to any developer-owned server:
- Your Discord account credentials, tokens, email address, or user ID.
- Your IP address, device identifiers, or browsing history.
- Analytics, telemetry, or crash reports.

## 2. Local Data Processing
To display your currently playing music on Discord, the Application processes the following data **strictly on your local device**:
- **Windows Media Session (SMTC) Metadata:** Track title, artist name, album name, playback status (playing/paused), track duration/position, and the media player's application name.
- **Local Configuration & Cache:** Your preferences (such as app filter lists and display toggles) are saved locally in `config.json`, and resolved album artwork URLs are cached locally in `artwork_cache.json`.

## 3. Third-Party Requests
- **Discord Desktop Client:** Track metadata is sent locally via Discord's IPC pipe to your running Discord Desktop client to update your Rich Presence.
- **Album Artwork Lookup (Optional):** If *Auto Cover Album* is enabled, the Application sends only the **track title and artist name** to public, unauthenticated APIs (iTunes Search API and Deezer API) to fetch an album cover image URL. No personal or Discord account data is included in these requests.

## 4. Data Retention & Deletion
All configuration and cache files (`config.json`, `artwork_cache.json`) are stored solely on your computer. You can delete them at any time by removing those files or uninstalling the Application.

## 5. Children's Privacy
The Application is not directed to individuals under the minimum age required by Discord's Terms of Service. We do not knowingly collect any personal information from anyone.

## 6. Changes to This Policy
We may update this Privacy Policy from time to time. Any updates will be reflected by the "Last Updated" date at the top of this document.

## 7. Contact
If you have any questions about this Privacy Policy, please open an issue on the project's GitHub repository.
