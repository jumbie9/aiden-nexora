# Aiden Aether 2.7 — upgrade
Aiden Aether is the new identity of the autonomous Machine. The name combines the idea of a technological nexus with the futuristic feel of a new era. This release is a rebrand of the 2.4 functionality, not a new model or a new intelligence claim.

## Fresh installation
Follow COMPLETE_INSTALLATION_GUIDE.md. Install with install_complete.bat; launch with start_machine.bat. Use NEXORA_ environment variables as documented.

## Existing version 2.4 installation
1. Stop the previous server with Ctrl+C and make a copy of its entire data folder in a safe location.
2. Extract the new package into a separate folder. Copy your complete previous data folder into the new application directory. If you use a custom data location, set NEXORA_DATA to the copied directory before starting. Leave the old installation and original data untouched until the migration is verified.
3. Do not copy the previous .venv. Run install_complete.bat, then start_machine.bat.
4. On first boot, if no renamed database exists, Nexora copies the previous database using SQLite's backup API and checks database integrity. The old database file is retained as a fallback. If both exist, it uses the new one and does not overwrite it.
5. Existing images, private artwork, model caches, settings, password and ranking code have unchanged data directory locations. Check conversation history, knowledge records and image history after the first launch. The autonomous engine retains the previous opt-in setting; pause it in Admin Lab if you do not want it active.
6. Update any external scripts or deployment settings from the old environment variable prefix to NEXORA_. The application request header is X-Nexora-Request. Hosted deployments must use the new names. Existing saved files are not deleted or renamed on disk.
7. The new local database is data/nexora.sqlite3. For backup/restore use the new filename. Do not delete older backups until the new system is confirmed working.
