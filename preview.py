"""Local preview with explicit web MIME types on Windows and Unix."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser

ROOT = Path(__file__).resolve().parent

class PreviewHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        '.js': 'text/javascript',
        '.css': 'text/css',
        '.json': 'application/json',
        '.webmanifest': 'application/manifest+json',
        '.html': 'text/html',
    }


def main():
    parser = argparse.ArgumentParser(description='Preview the phone reader locally')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--project-path', action='store_true', help='Preview under /site/ to test nested deployment paths')
    args = parser.parse_args()
    root = ROOT if args.project_path else ROOT / 'site'
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(PreviewHandler, directory=str(root)))
    url = f'http://127.0.0.1:{server.server_port}' + ('/site/' if args.project_path else '/')
    print('Mobile preview:', url, flush=True)
    print('Local preview only. Close this terminal to stop.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
