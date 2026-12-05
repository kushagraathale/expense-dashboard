# Expense dashboard

A private expense tracker that runs entirely in your browser.

- Your data is encrypted in the browser with AES-256-GCM, using a key derived from your passphrase (PBKDF2-SHA256, 600,000 iterations). Only the encrypted vault is stored, in this browser's localStorage.
- The page makes no requests to other sites. Fonts and the PDF reader (pdf.js) are bundled, and a strict Content-Security-Policy blocks everything else.
- The page locks itself after a period of inactivity. You can also lock it yourself from the sidebar.
- **Your passphrase cannot be recovered.** Use **Security → Download encrypted backup** regularly. A backup also lets you move your data to another browser or device.

`src/` holds the source files and the build script (`python3 src/build.py <vendor-dir>`) that produce the site.
