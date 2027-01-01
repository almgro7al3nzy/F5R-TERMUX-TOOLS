# Termux Android: automatic error logging

## Runtime behavior

- Logs are created under the project-local \`logs/\` directory.
- \`f5r.log\` records normal application activity and warnings.
- \`error.log\` records errors and uncaught exceptions.
- Both files rotate at approximately 1 MB and retain up to three older files.
- The application installs main-thread and worker-thread exception hooks.
- HTTP request failures are logged by the local server.
- The dashboard reads a redacted summary from the project's own \`logs/error.log\` files at \`/api/errors\`.

## Privacy and safety

- Common API-key, password, bearer-token and provider-key patterns are redacted before log persistence.
- The dashboard shows only the first line of each error record, not full tracebacks.
- Common errors receive local, rule-based diagnostic hints (missing modules, storage permissions, occupied ports, full storage, SQLite locks, encoding, and network timeouts). Hints never execute commands or change settings.
- Log files are local to the project. Do not upload them publicly; paths, device details, prompts or other private content may still appear in diagnostic context.
- On filesystems that support POSIX permissions, log files are set to owner read/write (0600).
- No log entry is used to execute a command or modify Android, Termux, router, or network settings.

## Termux setup

\`\`\`bash
pkg update
pkg install python git
cd /sdcard/TOOLS/public/F5R_TERMUX_TOOLS
git pull --ff-only origin main
bash scripts/install.sh
bash scripts/run.sh
\`\`\`

Open \`http://127.0.0.1:8765\` in the phone browser. The dashboard's **سجل الأخطاء التلقائي** section shows recent error summaries. The raw local file is \`logs/error.log\`.

## Safe diagnostic handoff

When reporting a problem, share the error timestamp and short redacted message first. Do not paste API keys, passwords, cookies, session tokens, or the complete log unless it has been reviewed and sanitized.

## Verification scope

The installer runs Python bytecode compilation and the repository's unittest suite. GitHub Actions runs the same checks on its Linux runner. These checks do not replace a real-device test on the user's Android/Termux version, storage layout, and browser.
