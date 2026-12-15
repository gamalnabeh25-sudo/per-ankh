"""Static server for the review captures: tells the browser what a .webp is.

Python 3.10's http.server here serves .webp as application/octet-stream, and Chrome
then refuses to paint it in an <img>, which made every capture show an empty slot.
"""
import functools, http.server, socketserver, sys

class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map)
    extensions_map.update({".webp": "image/webp", ".avif": "image/avif", ".mjs": "text/javascript"})

def serve(root, port):
    handler = functools.partial(H, directory=root)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    return httpd

if __name__ == "__main__":
    serve(sys.argv[1], int(sys.argv[2])).serve_forever()
