# F5R Enterprise — Android, Windows and local proxy

## Platform experience
- The same responsive web workspace runs on Windows and Android/Termux.
- On Android, open `http://127.0.0.1:8765` in Chrome and use the browser's **Install app / Add to Home screen** action. The PWA shell caches static UI assets; API data remains local and is not cached.
- On Windows, use `scripts\\install_windows.ps1` then `scripts\\run_windows.ps1`.
- Data, logs, workspace and backups are kept in the project directory.

## Psiphon integration
- On Windows, F5R can start the desktop Psiphon executable on application startup when the saved `auto_start_psiphon` setting is enabled.
- Startup is guarded by Authenticode validation: the executable must have a valid signature whose signer identifies Psiphon Inc.
- F5R detects the active local HTTP proxy from the current Windows user proxy settings and uses it for Python outbound HTTP/HTTPS requests.
- A manual HTTP/HTTPS proxy can also be configured in the Connectivity panel.
- F5R does **not** modify Windows global proxy settings, VPN adapters, firewall rules, routes, or expose a proxy to the LAN.
- SOCKS endpoints are displayed only when detected by Psiphon metadata; the Python standard-library provider client currently uses the HTTP/HTTPS proxy.
- Psiphon's full-device VPN mode and its application-level local proxy are different modes. The app does not force a VPN mode or promise access to every blocked service.

## Local processing and cost controls
- CSV analytics, project management, diagnostics, SQLite, file handling and error analysis are local.
- AI Council defaults to local simulation. Live provider requests happen only after the user selects live mode and configures a provider API key; those requests may incur provider charges.
- This release does not install or download local language models, GPU render engines, OCR, video encoders or image-generation models automatically. Advanced rendering requires a compatible local engine and hardware; the UI explains this rather than silently using paid cloud services.

## Safety
- Default server binding remains loopback-only.
- No API keys, proxy credentials or tokens are written to the network settings file.
- No automatic firewall changes or public exposure.
- Logs are redacted; never place secrets in project names or file names.

## Optional local AI runtime
- F5R can use Ollama at http://127.0.0.1:11434 as a local AI Council provider.
- It discovers locally installed model names and bypasses the configured outbound proxy for localhost requests.
- Ollama and a compatible model must be installed separately; F5R does not download large models or consume cloud credits automatically.

