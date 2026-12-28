# Kuzco v1.6.0

This maintenance release improves authorization, reliability, and version
consistency for the local-first macOS assistant. It uses the existing source
installation on Apple Silicon with local audio and LM Studio inference. Follow
the [setup instructions](README.md#install) and [runtime guide](docs/RUNTIME.md).

- **Weather:** Location and forecast calls require trusted weather intent.
  Greeting composition and supported immediate weather follow-ups retain narrow
  authorization. Unrelated turns clear follow-up authority.
- **Memory:** Persistent changes require explicit commands. Reminder, task, and
  appointment wording no longer falls into a memory mutation by accident.
- **Reminders:** Removal requires a substantive, unique title. Ambiguous and
  multiple matches leave reminders untouched.
- **Experimental model switching:** Kuzco checks that the target is available
  before unloading a configured model. If loading then fails, it attempts to
  restore the previous model and reports whether restoration succeeded.
- **Web queries:** A bounded set of geographic equivalents, such as NYC and
  New York City, works without widening authorization to unrelated terms.
- **Version and branding:** CLI and native bundle metadata report 1.6.0.
  Current CLI and voice labels say Kuzco. Older response prefixes are still
  recognized for private background-log filtering.
- **HTTP identity:** The setup downloader and page reader derive their User-Agent
  versions from the same project metadata as the CLI.

For persistent memory, try “Remember that my favorite coffee is Kenyan,”
“What do you remember about my favorite coffee?”, “Update my memory about my
favorite coffee to Colombian,” or “Forget my memory about my favorite coffee.”
Use the exact stored subject to update or forget. For a task, say “Remind me …”
to use Apple Reminders.

Qualification includes 417 automated tests, with isolated or mocked checks for
security-sensitive operations. Installed native identities were verified, and
prior live checks on the same artifacts exercised microphone initialization,
read-only Calendar and Reminders access, the Weather location helper, and a
public MapKit lookup. Live integration coverage is representative.

Use a local, unsynced runtime directory. File Provider-managed folders can add
Finder metadata that interferes with strict bundle signature verification.
Setup still requires local models, the documented LM Studio template, native
build tools, and macOS permissions. See the [README](README.md#known-limitations)
for other limitations and [v1.5.0 notes](RELEASE_NOTES_v1.5.0.md) for release history.
