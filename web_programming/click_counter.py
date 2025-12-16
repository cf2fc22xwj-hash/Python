# /// script
# requires-python = ">=3.13"
# ///

"""
Serve a minimal web page with a button that counts clicks on the client side.

Run:
    python web_programming/click_counter.py

Then open http://localhost:8000 in a browser to use the counter.
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
from textwrap import dedent
from typing import ClassVar


HTML_PAGE: str = dedent(
    """
    <!doctype html>
    <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Click Counter</title>
            <style>
                :root {
                    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
                    color: #0f172a;
                    background: #f8fafc;
                    line-height: 1.5;
                }
                body {
                    display: flex;
                    min-height: 100vh;
                    align-items: center;
                    justify-content: center;
                    margin: 0;
                }
                .card {
                    background: white;
                    border: 1px solid #e2e8f0;
                    border-radius: 12px;
                    padding: 24px 28px;
                    box-shadow: 0 8px 30px rgba(15, 23, 42, 0.08);
                    text-align: center;
                    min-width: 280px;
                }
                button {
                    background: #2563eb;
                    color: white;
                    border: none;
                    border-radius: 10px;
                    padding: 12px 18px;
                    font-size: 1rem;
                    cursor: pointer;
                    transition: transform 120ms ease, box-shadow 120ms ease;
                    box-shadow: 0 10px 25px rgba(37, 99, 235, 0.3);
                }
                button:active {
                    transform: translateY(1px);
                    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.25);
                }
                .count {
                    font-weight: 700;
                    font-size: 2rem;
                    margin: 16px 0 0;
                }
                .hint {
                    color: #475569;
                    margin: 0 0 14px;
                }
            </style>
        </head>
        <body>
            <div class="card">
                <p class="hint">Click the button to increase the counter.</p>
                <button id="clicker" type="button">Click me</button>
                <div class="count"><span id="count">0</span> clicks</div>
            </div>
            <script>
                const countElement = document.getElementById("count");
                const button = document.getElementById("clicker");
                const storageKey = "click-counter-total";

                const getSavedCount = () => {
                    const saved = localStorage.getItem(storageKey);
                    return Number.isInteger(Number(saved)) ? Number(saved) : 0;
                };

                let count = getSavedCount();
                countElement.textContent = count;

                button.addEventListener("click", () => {
                    count += 1;
                    countElement.textContent = count;
                    localStorage.setItem(storageKey, count);
                });
            </script>
        </body>
    </html>
    """
).strip()


class ClickCounterHandler(BaseHTTPRequestHandler):
    """Serve a single HTML page with a click counter."""

    server_version: ClassVar[str] = "ClickCounterHTTP/1.0"

    def do_GET(self) -> None:  # noqa: N802 - http.server naming convention
        if self.path not in {"/", "/index.html"}:
            self.send_error(404, "File not found")
            return

        encoded = HTML_PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def serve(host: str = "0.0.0.0", port: int = 8000) -> None:
    """Start the HTTP server and serve the click counter page."""
    with HTTPServer((host, port), ClickCounterHandler) as httpd:
        print(f"Serving click counter at http://{host}:{port} (Ctrl+C to stop)")
        httpd.serve_forever()


if __name__ == "__main__":
    serve()
